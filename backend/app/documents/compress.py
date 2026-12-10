"""PDF/DOCX compression and DOCX merging. Pure functions (no web code) so they are easy to test."""
import io, zipfile

LEVELS = {"low": 85, "medium": 65, "high": 45}   # JPEG quality per level

def compress_pdf(data: bytes, level: str = "medium") -> bytes:
    from pypdf import PdfReader, PdfWriter
    q = LEVELS.get(level, 65)
    r = PdfReader(io.BytesIO(data)); w = PdfWriter(clone_from=r)
    for page in w.pages:
        try: page.compress_content_streams()
        except Exception: pass
        try:
            for img in page.images:                      # re-encode embedded images at lower quality
                try: img.replace(img.image, quality=q)
                except Exception: pass
        except Exception: pass
    try: w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    except Exception: pass
    out = io.BytesIO(); w.write(out); res = out.getvalue()
    return res if len(res) < len(data) else data          # never return a bigger file

def compress_docx(data: bytes, level: str = "medium") -> bytes:
    from PIL import Image
    q = LEVELS.get(level, 65); max_w = {"low": 2400, "medium": 1600, "high": 1100}.get(level, 1600)
    zin = zipfile.ZipFile(io.BytesIO(data)); out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for item in zin.infolist():
            blob = zin.read(item.filename); name = item.filename.lower()
            if name.startswith("word/media/") and name.endswith((".jpg", ".jpeg", ".png")):
                try:
                    im = Image.open(io.BytesIO(blob)); im.load()
                    if im.width > max_w: im = im.resize((max_w, int(im.height * max_w / im.width)))
                    b = io.BytesIO()
                    if name.endswith(".png"): im.save(b, "PNG", optimize=True)
                    else: im.convert("RGB").save(b, "JPEG", quality=q, optimize=True)
                    if len(b.getvalue()) < len(blob): blob = b.getvalue()   # keep only if smaller; file name unchanged
                except Exception: pass
            zout.writestr(item, blob)
    res = out.getvalue()
    return res if len(res) < len(data) else data

def merge_docx(files: list[bytes]) -> tuple[bytes, str]:
    """Returns (merged_docx, note). Uses docxcompose (keeps images/styles) when installed, otherwise a text-only fallback."""
    try:
        from docx import Document
        from docxcompose.composer import Composer
        master = Document(io.BytesIO(files[0])); comp = Composer(master)
        for f in files[1:]: comp.append(Document(io.BytesIO(f)))
        out = io.BytesIO(); comp.save(out); return out.getvalue(), "Merged with formatting and images preserved."
    except ImportError:
        from .blocks import docx_to_html, html_to_docx
        html = "<hr>".join(docx_to_html(f) for f in files)   # <hr> = page break between documents
        return html_to_docx(html), "Merged as text, headings, lists and tables. Images and headers/footers were not kept (install docxcompose for full fidelity)."
