"""ProofPath Studio. IMPORTANT: nothing in this file imports or calls credit charging. Studio is free by design."""
import io, os, json, re, shutil, subprocess, tempfile, zipfile, uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, Query
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db, SessionLocal
from ..documents import blocks as B, office as O
from ..documents.templates import TEMPLATES
from ..models import Document, DocumentVersion, Conversion, User
from .deps import current_user, owned

router = APIRouter()
MIME = {"docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "pdf": "application/pdf", "txt": "text/plain", "md": "text/markdown", "html": "text/html",
        "csv": "text/csv", "json": "application/json", "rtf": "application/rtf", "odt": "application/vnd.oasis.opendocument.text", "ods": "application/vnd.oasis.opendocument.spreadsheet", "odp": "application/vnd.oasis.opendocument.presentation"}
TEXT_EXT = {"txt", "md", "html", "csv", "json"}
SOFFICE = shutil.which("soffice") or shutil.which("libreoffice")

def user_dir(uid): p = os.path.join(settings.STORAGE_DIR, str(uid)); os.makedirs(p, exist_ok=True); return p
def safe_name(s): return re.sub(r"[^\w.\- ]", "_", s)[:120] or "file"

def doc_json(d, full=False):
    o = {"id": d.id, "title": d.title, "kind": d.kind, "ext": d.ext, "folder": d.folder, "size": d.size, "created_at": d.created_at, "updated_at": d.updated_at}
    if full: o["content"] = d.content if d.kind != "file" else ""
    return o

def sniff(data: bytes, ext: str):
    if ext == "pdf" and data[:5] != b"%PDF-": raise HTTPException(415, "Not a valid PDF")
    if ext in ("docx", "xlsx", "pptx", "odt", "ods", "odp") and data[:2] != b"PK": raise HTTPException(415, f"Not a valid .{ext} file")

# ---- bytes for any document in any supported export ----
def doc_bytes(d: Document, fmt: str | None = None) -> tuple[bytes, str]:
    fmt = (fmt or d.ext or d.kind).lower()
    if d.kind == "docx":
        if fmt == "docx": return B.html_to_docx(d.content), "docx"
        if fmt == "pdf": return B.blocks_to_pdf(B.html_to_blocks(d.content), d.title), "pdf"
        if fmt == "txt": return B.html_to_text(d.content).encode(), "txt"
        if fmt == "html": return f"<!doctype html><meta charset=utf-8><title>{d.title}</title>{d.content}".encode(), "html"
        if fmt == "md": return B.html_to_text(d.content).encode(), "md"
    if d.kind == "pptx":
        data = O.pptx_from_json(json.loads(d.content or "{}"))
        if fmt == "pptx": return data, "pptx"
        if fmt == "pdf": return convert_office(data, "pptx", "pdf"), "pdf"
    if d.kind == "xlsx":
        js = json.loads(d.content or "{}")
        if fmt == "xlsx": return O.xlsx_from_json(js), "xlsx"
        if fmt == "csv": return O.json_to_csv(js).encode(), "csv"
        if fmt == "pdf": return convert_office(O.xlsx_from_json(js), "xlsx", "pdf"), "pdf"
    if d.kind == "text":
        if fmt == d.ext: return d.content.encode(), d.ext
        if d.ext == "md" and fmt == "html": return B.markdown_to_html(d.content).encode(), "html"
        if d.ext == "md" and fmt == "docx": return B.html_to_docx(B.markdown_to_html(d.content)), "docx"
        if d.ext == "html" and fmt == "txt": return B.html_to_text(d.content).encode(), "txt"
        if d.ext == "html" and fmt == "docx": return B.html_to_docx(d.content), "docx"
        if d.ext == "txt" and fmt == "docx": return B.html_to_docx("".join(f"<p>{B.escape(l)}</p>" for l in d.content.splitlines())), "docx"
        if d.ext == "csv" and fmt == "xlsx": return O.xlsx_from_json(O.csv_to_json(d.content)), "xlsx"
        if fmt == "pdf": return B.blocks_to_pdf(B.html_to_blocks("".join(f"<p>{B.escape(l)}</p>" for l in d.content.splitlines())), d.title), "pdf"
    if d.kind == "file":
        data = open(d.file_path, "rb").read()
        if fmt == d.ext: return data, d.ext
        if d.ext == "xlsx" and fmt == "csv": return O.json_to_csv(O.xlsx_to_json(data)).encode(), "csv"
        return convert_office(data, d.ext, fmt), fmt
    if d.kind in ("docx", "pptx", "xlsx") and fmt in ("odt", "ods", "odp", "rtf"):
        data, src = doc_bytes(d, d.kind); return convert_office(data, src, fmt), fmt
    raise HTTPException(422, f"Conversion {d.kind}/{d.ext} -> {fmt} is not supported")

def convert_office(data: bytes, src: str, target: str) -> bytes:
    """LibreOffice headless conversion. Raises a clear error when LibreOffice is not installed."""
    if not SOFFICE: raise HTTPException(503, "This conversion needs LibreOffice, which is not installed on the server. Install it or use the Docker image.")
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, f"in.{src}"); open(inp, "wb").write(data)
        try: subprocess.run([SOFFICE, "--headless", "--norestore", f"-env:UserInstallation=file://{td}/profile", "--convert-to", target, "--outdir", td, inp], check=True, timeout=90, capture_output=True)
        except Exception: raise HTTPException(500, "LibreOffice conversion failed. Your original file is unchanged.")
        out = os.path.join(td, f"in.{target}")
        if not os.path.exists(out): raise HTTPException(500, "Conversion produced no output")
        return open(out, "rb").read()

# ---------------- CRUD ----------------
@router.get("/documents/templates")
def templates(): return [{"id": k, "title": v["title"], "kind": v["kind"]} for k, v in TEMPLATES.items()]

class NewDoc(BaseModel):
    title: str = Field(default="Untitled", max_length=200); kind: str = "docx"; folder: str = Field(default="", max_length=200); template: str | None = None; content: str | None = None
@router.post("/documents")
def create(b: NewDoc, u: User = Depends(current_user), db: Session = Depends(get_db)):
    kind, content, title, ext = b.kind, b.content or "", b.title, b.kind
    if b.template:
        t = TEMPLATES.get(b.template)
        if not t: raise HTTPException(404, "Unknown template")
        kind, title = t["kind"], b.title if b.title != "Untitled" else t["title"]; content = t["content"] if isinstance(t["content"], str) else json.dumps(t["content"]); ext = kind
    elif kind == "pptx" and not content: content = json.dumps({"theme": "midnight", "slides": [{"layout": "title", "title": "Untitled presentation", "body": "Subtitle"}]})
    elif kind == "xlsx" and not content: content = json.dumps({"sheets": [{"name": "Sheet1", "rows": [[""] * 8 for _ in range(20)], "styles": {}}]})
    elif kind in TEXT_EXT: ext = kind; kind = "text"
    elif kind != "docx": raise HTTPException(422, "Unsupported kind")
    d = Document(user_id=u.id, title=title, kind=kind, ext=ext, folder=b.folder.strip("/"), content=content, size=len(content)); db.add(d); db.commit(); return doc_json(d, True)

@router.get("/documents")
def list_docs(kind: str | None = None, q: str | None = None, folder: str | None = None, sort: str = "updated", page: int = Query(1, ge=1), per_page: int = Query(50, le=100), u: User = Depends(current_user), db: Session = Depends(get_db)):
    s = select(Document).where(Document.user_id == u.id)
    if kind: s = s.where(Document.kind == kind) if kind != "text" else s.where(Document.kind.in_(["text", "file"]))
    if folder is not None: s = s.where(Document.folder == folder)
    if q: s = s.where(Document.title.ilike(f"%{q}%"))
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    s = s.order_by({"name": Document.title, "created": Document.created_at.desc()}.get(sort, Document.updated_at.desc())).offset((page - 1) * per_page).limit(per_page)
    folders = sorted({f for f in db.scalars(select(Document.folder).where(Document.user_id == u.id)) if f})
    return {"items": [doc_json(d) for d in db.scalars(s)], "total": total, "folders": folders}

@router.get("/documents/{did}")
def get_doc(did: int, u: User = Depends(current_user), db: Session = Depends(get_db)): return doc_json(owned(db, Document, did, u), True)

class Upd(BaseModel): title: str | None = Field(default=None, max_length=200); folder: str | None = Field(default=None, max_length=200); content: str | None = None
@router.put("/documents/{did}")
def update(did: int, b: Upd, u: User = Depends(current_user), db: Session = Depends(get_db)):
    d = owned(db, Document, did, u)
    if b.title is not None: d.title = b.title
    if b.folder is not None: d.folder = b.folder.strip("/")
    if b.content is not None and d.kind != "file":
        if len(b.content) > 15_000_000: raise HTTPException(413, "Document too large")
        if d.content: db.add(DocumentVersion(document_id=d.id, content=d.content))
        d.content = b.content; d.size = len(b.content)
        old = db.scalars(select(DocumentVersion.id).where(DocumentVersion.document_id == d.id).order_by(DocumentVersion.id.desc()).offset(20)).all()
        for vid in old: db.delete(db.get(DocumentVersion, vid))
    db.commit(); return doc_json(d)

@router.delete("/documents/{did}")
def delete(did: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    d = owned(db, Document, did, u)
    if d.file_path and os.path.exists(d.file_path): os.remove(d.file_path)
    for v in db.scalars(select(DocumentVersion).where(DocumentVersion.document_id == did)): db.delete(v)
    db.delete(d); db.commit(); return {"ok": True}

@router.get("/documents/{did}/download")
def download(did: int, format: str | None = None, u: User = Depends(current_user), db: Session = Depends(get_db)):
    d = owned(db, Document, did, u); data, ext = doc_bytes(d, format)   # free: no credit check, no watermark
    return StreamingResponse(io.BytesIO(data), media_type=MIME.get(ext, "application/octet-stream"), headers={"Content-Disposition": f'attachment; filename="{safe_name(d.title)}.{ext}"'})

@router.get("/documents/{did}/versions")
def versions(did: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    owned(db, Document, did, u); return [{"id": v.id, "created_at": v.created_at} for v in db.scalars(select(DocumentVersion).where(DocumentVersion.document_id == did).order_by(DocumentVersion.id.desc()).limit(20))]

@router.post("/documents/{did}/restore/{vid}")
def restore(did: int, vid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    d = owned(db, Document, did, u); v = db.get(DocumentVersion, vid)
    if not v or v.document_id != did: raise HTTPException(404, "Not found")
    db.add(DocumentVersion(document_id=did, content=d.content)); d.content = v.content; db.commit(); return doc_json(d, True)

@router.post("/documents/upload")
def upload(file: UploadFile = File(...), folder: str = Form(""), u: User = Depends(current_user), db: Session = Depends(get_db)):
    name = file.filename or "file"; ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""; title = name.rsplit(".", 1)[0]
    data = file.file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024: raise HTTPException(413, f"File larger than {settings.MAX_UPLOAD_MB} MB")
    if ext not in MIME: raise HTTPException(415, "Unsupported file type")
    sniff(data, ext); note = ""
    try:
        if ext == "docx": d = Document(user_id=u.id, title=title, kind="docx", ext="docx", folder=folder, content=B.docx_to_html(data)); note = "Imported as editable text. Complex layout (headers, text boxes, images) may be simplified."
        elif ext == "xlsx": d = Document(user_id=u.id, title=title, kind="xlsx", ext="xlsx", folder=folder, content=json.dumps(O.xlsx_to_json(data))); note = "Imported values, formulas and bold. Other formatting is not imported."
        elif ext == "csv": d = Document(user_id=u.id, title=title, kind="xlsx", ext="xlsx", folder=folder, content=json.dumps(O.csv_to_json(data.decode("utf-8", "ignore"), title[:31])))
        elif ext in TEXT_EXT: d = Document(user_id=u.id, title=title, kind="text", ext=ext, folder=folder, content=data.decode("utf-8", "ignore"))
        else:
            path = os.path.join(user_dir(u.id), f"{uuid.uuid4().hex}.{ext}"); open(path, "wb").write(data)
            d = Document(user_id=u.id, title=title, kind="file", ext=ext, folder=folder, file_path=path, size=len(data))
            note = "Stored as a file. It can be downloaded and converted, but not edited in the browser." if ext != "pdf" else "Use PDF Tools to modify this PDF."
    except HTTPException: raise
    except Exception: raise HTTPException(422, "This file could not be read. It may be corrupted.")
    if d.kind != "file": d.size = len(d.content)
    db.add(d); db.commit(); return {**doc_json(d), "note": note}

# ---------------- PDF tools (stateless; free) ----------------
def parse_pages(spec: str, n: int) -> list[int]:
    out = []
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part: continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m: raise HTTPException(422, f"Bad page range '{part}'")
        a = int(m.group(1)); b = int(m.group(2) or a)
        if a < 1 or b > n or a > b: raise HTTPException(422, f"Page range {part} is outside 1-{n}")
        out += range(a - 1, b)
    return out

def read_pdf(f: UploadFile):
    from pypdf import PdfReader
    data = f.file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024: raise HTTPException(413, f"PDF larger than {settings.MAX_UPLOAD_MB} MB")
    if data[:5] != b"%PDF-": raise HTTPException(415, f"{f.filename}: not a valid PDF")
    try:
        r = PdfReader(io.BytesIO(data))
        if r.is_encrypted: raise HTTPException(422, f"{f.filename}: encrypted PDFs are not supported")
        if len(r.pages) > settings.MAX_PDF_PAGES: raise HTTPException(413, f"PDF has more than {settings.MAX_PDF_PAGES} pages")
        return r
    except HTTPException: raise
    except Exception: raise HTTPException(422, f"{f.filename}: the PDF is damaged and could not be opened")

@router.post("/pdf/info")
def pdf_info(file: UploadFile = File(...), u: User = Depends(current_user)):
    r = read_pdf(file); return {"pages": len(r.pages)}

@router.post("/pdf/process")
def pdf_process(op: str = Form(...), files: list[UploadFile] = File(...), pages: str = Form(""), angle: int = Form(90), params: str = Form("{}"), u: User = Depends(current_user)):
    from pypdf import PdfWriter
    from reportlab.pdfgen import canvas
    try: p = json.loads(params)
    except Exception: raise HTTPException(422, "Bad params")
    readers = [read_pdf(f) for f in files]; r = readers[0]; n = len(r.pages); w = PdfWriter()
    if op == "merge":
        if len(readers) < 2: raise HTTPException(422, "Select at least two PDFs")
        for rd in readers:
            for pg in rd.pages: w.add_page(pg)
    elif op == "extract":
        for i in parse_pages(pages, n): w.add_page(r.pages[i])
    elif op == "delete":
        rm = set(parse_pages(pages, n))
        if len(rm) >= n: raise HTTPException(422, "Cannot delete every page")
        for i in range(n):
            if i not in rm: w.add_page(r.pages[i])
    elif op == "reorder":
        order = parse_pages(pages, n)
        if sorted(order) != list(range(n)): raise HTTPException(422, f"Order must list every page 1-{n} exactly once, e.g. 3,1,2")
        for i in order: w.add_page(r.pages[i])
    elif op == "rotate":
        if angle not in (90, 180, 270): raise HTTPException(422, "Angle must be 90, 180 or 270")
        sel = set(parse_pages(pages, n)) if pages.strip() else set(range(n))
        for i, pg in enumerate(r.pages):
            if i in sel: pg.rotate(angle)
            w.add_page(pg)
    elif op == "split":
        bio = io.BytesIO()
        with zipfile.ZipFile(bio, "w") as z:
            for i in range(n):
                ww = PdfWriter(); ww.add_page(r.pages[i]); b = io.BytesIO(); ww.write(b); z.writestr(f"page-{i + 1}.pdf", b.getvalue())
        return Response(bio.getvalue(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="split.zip"'})
    elif op in ("number", "annotate"):
        texts, rects = p.get("texts", []), p.get("rects", [])
        for i, pg in enumerate(r.pages):
            W, H = float(pg.mediabox.width), float(pg.mediabox.height); buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W, H)); draw = False
            if op == "number": c.setFont("Helvetica", 9); c.drawCentredString(W / 2, 20, f"{i + 1} / {n}"); draw = True
            for t in texts:
                if int(t.get("page", 1)) == i + 1: c.setFont("Helvetica", float(t.get("size", 14))); c.setFillColorRGB(*[float(x) for x in t.get("color", [0, 0, 0])]); c.drawString(float(t["x"]), H - float(t["y"]), str(t["text"])[:500]); draw = True
            for s in rects:
                if int(s.get("page", 1)) == i + 1:
                    c.setStrokeColorRGB(*[float(x) for x in s.get("color", [1, .8, 0])]); c.setFillColorRGB(*[float(x) for x in s.get("color", [1, .8, 0])])
                    if s.get("fill", True): c.setFillAlpha(0.35)
                    c.rect(float(s["x"]), H - float(s["y"]) - float(s["h"]), float(s["w"]), float(s["h"]), stroke=0 if s.get("fill", True) else 1, fill=1 if s.get("fill", True) else 0); draw = True
            if draw:
                c.save(); buf.seek(0)
                from pypdf import PdfReader as R2
                pg.merge_page(R2(buf).pages[0])
            w.add_page(pg)
    else: raise HTTPException(422, "Unknown operation")
    out = io.BytesIO(); w.write(out)
    return Response(out.getvalue(), media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="result.pdf"'})

# ---------------- conversions (background job) ----------------
NATIVE = {"docx": ["pdf", "txt", "html", "md"], "pptx": ["pdf"], "xlsx": ["csv", "pdf"], "md": ["html", "docx", "pdf"], "txt": ["docx", "pdf"], "html": ["txt", "docx"], "csv": ["xlsx"]}
LO = {"docx": ["odt", "rtf"], "doc": ["docx", "pdf"], "odt": ["docx", "pdf", "txt"], "ods": ["xlsx", "pdf", "csv"], "odp": ["pptx", "pdf"], "rtf": ["docx", "pdf"], "xlsx": ["ods"], "pptx": ["odp"], "ppt": ["pptx", "pdf"], "xls": ["xlsx"]}
def formats():
    m = {k: list(v) for k, v in NATIVE.items()}
    if SOFFICE:
        for k, v in LO.items(): m[k] = sorted(set(m.get(k, []) + v))
    return m

@router.get("/conversions/formats")
def conv_formats():
    return {"supported": formats(), "libreoffice_available": bool(SOFFICE),
            "warnings": "Conversions may change fonts, spacing or layout. PDF to Word/Excel/PowerPoint is not supported. Always check the result."}

def run_job(cid: int):
    db = SessionLocal()
    try:
        c = db.get(Conversion, cid); c.status = "running"; db.commit()
        d = db.get(Document, c.document_id)
        try:
            data, ext = doc_bytes(d, c.target)
            path = os.path.join(user_dir(c.user_id), f"{uuid.uuid4().hex}.{ext}"); open(path, "wb").write(data)
            nd = Document(user_id=c.user_id, title=f"{d.title} (converted)", kind="file", ext=ext, folder=d.folder, file_path=path, size=len(data)); db.add(nd); db.flush()
            c.result_document_id = nd.id; c.status = "done"; c.warning = "Formatting may differ from the original; please review."
        except HTTPException as e: c.status = "failed"; c.error = str(e.detail)[:290]
        except Exception: c.status = "failed"; c.error = "Conversion failed. Your original document is unchanged."
        db.commit()
    finally: db.close()

class Conv(BaseModel): document_id: int; target: str
@router.post("/conversions")
def start_conv(b: Conv, bg: BackgroundTasks, u: User = Depends(current_user), db: Session = Depends(get_db)):
    d = owned(db, Document, b.document_id, u); src = d.ext or d.kind; t = b.target.lower()
    if t not in formats().get(src, []): raise HTTPException(422, f".{src} to .{t} is not supported" + ("" if SOFFICE else " (LibreOffice is not installed, so Office-format conversions are limited)"))
    c = Conversion(user_id=u.id, document_id=d.id, target=t); db.add(c); db.commit(); bg.add_task(run_job, c.id)
    return {"id": c.id, "status": c.status}

@router.get("/conversions/{cid}")
def conv_status(cid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    c = owned(db, Conversion, cid, u); return {"id": c.id, "status": c.status, "result_document_id": c.result_document_id, "warning": c.warning, "error": c.error}
