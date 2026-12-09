"""HTML (from the TipTap editor) -> neutral blocks -> DOCX / PDF / TXT renderers. Pure functions, fully testable."""
import re, io, base64, html as htmllib
from html.parser import HTMLParser
from xml.sax.saxutils import escape

class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []; self.runs = []; self.kind = "p"; self.align = None
        self.fmt = {"b": 0, "i": 0, "u": 0}; self.lists = []; self.tbl = None; self.row = None; self.cell = None

    def _flush(self):
        if self.runs and any(t.strip() for t, *_ in self.runs):
            self.blocks.append({"type": self.kind, "runs": self.runs, "align": self.align})
        self.runs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs); st = a.get("style", "") or ""
        m = re.search(r"text-align:\s*(left|center|right|justify)", st)
        if tag in ("p", "h1", "h2", "h3", "li", "blockquote"):
            self._flush(); self.align = m.group(1) if m else None
            self.kind = tag if tag != "li" else ("li-ol" if self.lists and self.lists[-1] == "ol" else "li-ul")
        elif tag in ("ul", "ol"): self._flush(); self.lists.append(tag)
        elif tag in ("strong", "b"): self.fmt["b"] += 1
        elif tag in ("em", "i"): self.fmt["i"] += 1
        elif tag == "u": self.fmt["u"] += 1
        elif tag == "br": self.runs.append(("\n", 0, 0, 0))
        elif tag == "hr": self._flush(); self.blocks.append({"type": "pagebreak"})
        elif tag == "table": self._flush(); self.tbl = []
        elif tag == "tr" and self.tbl is not None: self.row = []
        elif tag in ("td", "th") and self.row is not None: self.cell = ""
        elif tag == "img":
            src = a.get("src", "")
            m2 = re.match(r"data:image/(png|jpe?g|gif);base64,(.+)", src, re.S)
            if m2:
                self._flush()
                try: self.blocks.append({"type": "img", "data": base64.b64decode(m2.group(2))})
                except Exception: pass

    def handle_endtag(self, tag):
        if tag in ("p", "h1", "h2", "h3", "li", "blockquote") and self.cell is None:
            self._flush(); self.kind = "p"; self.align = None
        elif tag in ("ul", "ol") and self.lists: self.lists.pop()
        elif tag in ("strong", "b"): self.fmt["b"] = max(0, self.fmt["b"] - 1)
        elif tag in ("em", "i"): self.fmt["i"] = max(0, self.fmt["i"] - 1)
        elif tag == "u": self.fmt["u"] = max(0, self.fmt["u"] - 1)
        elif tag in ("td", "th") and self.cell is not None: self.row.append(self.cell.strip()); self.cell = None
        elif tag == "tr" and self.row is not None: self.tbl.append(self.row); self.row = None
        elif tag == "table" and self.tbl is not None:
            if self.tbl: self.blocks.append({"type": "table", "rows": self.tbl})
            self.tbl = None

    def handle_data(self, data):
        if self.cell is not None: self.cell += data; return
        if not data.strip() and not self.runs: return
        self.runs.append((data, self.fmt["b"] > 0, self.fmt["i"] > 0, self.fmt["u"] > 0))

def html_to_blocks(html: str) -> list[dict]:
    p = _Parser(); p.feed(html or ""); p._flush(); return p.blocks

def blocks_to_text(blocks) -> str:
    out = []
    for b in blocks:
        if b["type"] == "table": out.append("\n".join("\t".join(r) for r in b["rows"]))
        elif b["type"] in ("pagebreak", "img"): continue
        else:
            t = "".join(r[0] for r in b["runs"])
            out.append(("• " if b["type"] == "li-ul" else "- " if b["type"] == "li-ol" else "") + t)
    return "\n\n".join(out)

def html_to_text(html: str) -> str: return blocks_to_text(html_to_blocks(html))

# ---------- DOCX ----------
def blocks_to_docx(blocks) -> bytes:
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    doc = Document()
    al = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY}
    for b in blocks:
        t = b["type"]
        if t == "pagebreak": doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE); continue
        if t == "img":
            try: doc.add_picture(io.BytesIO(b["data"]), width=Inches(4.5))
            except Exception: pass
            continue
        if t == "table":
            rows = b["rows"]; cols = max(len(r) for r in rows)
            tb = doc.add_table(rows=len(rows), cols=cols); tb.style = "Table Grid"
            for i, r in enumerate(rows):
                for j, v in enumerate(r): tb.cell(i, j).text = v
            continue
        style = {"h1": "Heading 1", "h2": "Heading 2", "h3": "Heading 3", "li-ul": "List Bullet", "li-ol": "List Number", "blockquote": "Intense Quote"}.get(t)
        p = doc.add_paragraph(style=style)
        if b.get("align") in al: p.alignment = al[b["align"]]
        for text, bold, ital, und in b["runs"]:
            r = p.add_run(text.replace("\n", " ") if text != "\n" else ""); r.bold = bool(bold); r.italic = bool(ital); r.underline = bool(und)
            if text == "\n": r.add_break()
    bio = io.BytesIO(); doc.save(bio); return bio.getvalue()

def html_to_docx(html: str) -> bytes: return blocks_to_docx(html_to_blocks(html))

# ---------- PDF (native, no LibreOffice needed) ----------
def blocks_to_pdf(blocks, title="Document") -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_JUSTIFY, TA_LEFT
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image
    ss = getSampleStyleSheet(); bio = io.BytesIO()
    doc = SimpleDocTemplate(bio, pagesize=A4, title=title, leftMargin=54, rightMargin=54, topMargin=54, bottomMargin=54)
    amap = {"center": TA_CENTER, "right": TA_RIGHT, "justify": TA_JUSTIFY, "left": TA_LEFT}
    sty = {"h1": ss["Heading1"], "h2": ss["Heading2"], "h3": ss["Heading3"]}
    story = []
    def markup(runs):
        s = ""
        for text, b, i, u in runs:
            x = escape(text).replace("\n", "<br/>")
            if b: x = f"<b>{x}</b>"
            if i: x = f"<i>{x}</i>"
            if u: x = f"<u>{x}</u>"
            s += x
        return s
    n = 0
    for b in blocks:
        t = b["type"]
        if t == "pagebreak": story.append(PageBreak()); continue
        if t == "img":
            try:
                from PIL import Image as _I  # reportlab depends on pillow for images
                img = Image(io.BytesIO(b["data"])); r = min(1, 400 / img.drawWidth); img.drawWidth *= r; img.drawHeight *= r; story.append(img)
            except Exception: pass
            continue
        if t == "table":
            tb = Table([[Paragraph(escape(c), ss["BodyText"]) for c in r] for r in b["rows"]])
            tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")])); story += [tb, Spacer(1, 8)]; continue
        base = sty.get(t, ss["BodyText"])
        st = ParagraphStyle("x", parent=base, alignment=amap.get(b.get("align"), TA_LEFT))
        if t.startswith("li"):
            n = n + 1 if t == "li-ol" else 0
            st = ParagraphStyle("li", parent=st, leftIndent=18, bulletIndent=6)
            story.append(Paragraph(markup(b["runs"]), st, bulletText=f"{n}." if t == "li-ol" else "•"))
        else: story.append(Paragraph(markup(b["runs"]), st))
    if not story: story.append(Paragraph(" ", ss["BodyText"]))
    doc.build(story); return bio.getvalue()

# ---------- DOCX -> HTML (import) ----------
def docx_to_html(data: bytes) -> str:
    from docx import Document
    d = Document(io.BytesIO(data)); out = []
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    for child in d.element.body.iterchildren():
        if child.tag.endswith("}p"):
            p = Paragraph(child, d); s = (p.style.name or "").lower()
            inner = ""
            for r in p.runs:
                x = htmllib.escape(r.text)
                if r.bold: x = f"<strong>{x}</strong>"
                if r.italic: x = f"<em>{x}</em>"
                if r.underline: x = f"<u>{x}</u>"
                inner += x
            if not inner.strip(): continue
            tag = "h1" if "heading 1" in s or s == "title" else "h2" if "heading 2" in s else "h3" if "heading 3" in s else "p"
            if "list" in s: tag = "li"
            out.append(f"<{tag}>{inner}</{tag}>")
        elif child.tag.endswith("}tbl"):
            t = Table(child, d)
            out.append("<table>" + "".join("<tr>" + "".join(f"<td>{htmllib.escape(c.text)}</td>" for c in r.cells) + "</tr>" for r in t.rows) + "</table>")
    html = "".join(out)
    return re.sub(r"(<li>.*?</li>)+", lambda m: "<ul>" + m.group(0) + "</ul>", html, flags=re.S)

# ---------- Markdown (small subset) ----------
def markdown_to_html(md: str) -> str:
    out, in_ul = [], False
    def inline(s):
        s = htmllib.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s); return re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<em>\1</em>", s)
    for line in md.splitlines():
        m = re.match(r"(#{1,3})\s+(.*)", line)
        if re.match(r"\s*[-*]\s+", line):
            if not in_ul: out.append("<ul>"); in_ul = True
            out.append("<li>" + inline(re.sub(r'^\s*[-*]\s+', '', line)) + "</li>"); continue
        if in_ul: out.append("</ul>"); in_ul = False
        if m: out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>")
        elif line.strip(): out.append(f"<p>{inline(line)}</p>")
    if in_ul: out.append("</ul>")
    return "".join(out)
