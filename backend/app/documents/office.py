"""PPTX / XLSX builders from JSON documents + import helpers. Only features listed in the README are supported."""
import io, json, csv, base64, re
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter, column_index_from_string

THEMES = {
    "midnight": {"bg": "0B1020", "title": "FFFFFF", "text": "C9D1E8", "accent": "7C83FF"},
    "paper":    {"bg": "FFFFFF", "title": "111827", "text": "374151", "accent": "4F46E5"},
    "emerald":  {"bg": "F0FDF4", "title": "064E3B", "text": "14532D", "accent": "059669"},
    "sunset":   {"bg": "FFF7ED", "title": "7C2D12", "text": "431407", "accent": "EA580C"},
}
def _rgb(h): h = h.lstrip("#"); return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

def pptx_from_json(data: dict) -> bytes:
    th = THEMES.get(data.get("theme", "midnight"), THEMES["midnight"])
    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
    for s in data.get("slides", []) or [{"layout": "title", "title": "Untitled"}]:
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        bg = sl.background.fill; bg.solid(); bg.fore_color.rgb = _rgb(s.get("bg") or th["bg"])
        layout = s.get("layout", "content")
        def box(x, y, w, h, text, size, color, bold=False, bullets=False, center=False):
            tf = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame; tf.word_wrap = True
            lines = [l for l in (text or "").split("\n")] or [""]
            for i, line in enumerate(lines):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                r = p.add_run(); r.text = ("• " + line if bullets and line.strip() else line)
                r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = _rgb(color)
                if center: p.alignment = 2
        if layout == "title":
            box(1, 2.4, 11.3, 1.6, s.get("title", ""), 48, th["title"], True, center=True)
            box(1, 4.2, 11.3, 1.5, s.get("body", ""), 22, th["text"], center=True)
        else:
            box(0.8, 0.5, 11.7, 1.1, s.get("title", ""), 34, th["title"], True)
            bar = sl.shapes.add_shape(1, Inches(0.8), Inches(1.6), Inches(1.2), Inches(0.07)); bar.fill.solid(); bar.fill.fore_color.rgb = _rgb(th["accent"]); bar.line.fill.background()
            if layout == "two-column":
                box(0.8, 1.9, 5.7, 5, s.get("body", ""), 20, th["text"], bullets=True); box(6.8, 1.9, 5.7, 5, s.get("body2", ""), 20, th["text"], bullets=True)
            else:
                box(0.8, 1.9, 7.4 if s.get("image") else 11.7, 5, s.get("body", ""), 22, th["text"], bullets=True)
        img = s.get("image", "")
        m = re.match(r"data:image/(png|jpe?g|gif);base64,(.+)", img, re.S)
        if m:
            try: sl.shapes.add_picture(io.BytesIO(base64.b64decode(m.group(2))), Inches(8.6), Inches(1.9), width=Inches(4.2))
            except Exception: pass
        tb = s.get("table")
        if tb and tb[0]:
            rows, cols = len(tb), max(len(r) for r in tb)
            t = sl.shapes.add_table(rows, cols, Inches(0.8), Inches(4.4), Inches(11.7), Inches(0.4 * rows)).table
            for i, r in enumerate(tb):
                for j, v in enumerate(r): t.cell(i, j).text = str(v)
        if s.get("notes"): sl.notes_slide.notes_text_frame.text = s["notes"]
    bio = io.BytesIO(); prs.save(bio); return bio.getvalue()

def _style_cell(c, st):
    if not st: return
    c.font = Font(bold=bool(st.get("bold")), italic=bool(st.get("italic")), size=st.get("size", 11), color=(st.get("color") or "000000").lstrip("#"))
    if st.get("bg"): c.fill = PatternFill("solid", fgColor=st["bg"].lstrip("#"))
    if st.get("border"): s = Side(style="thin"); c.border = Border(left=s, right=s, top=s, bottom=s)
    if st.get("align"): c.alignment = Alignment(horizontal=st["align"])

def _num(v):
    if isinstance(v, str) and re.fullmatch(r"-?\d+(\.\d+)?", v.strip()): return float(v) if "." in v else int(v)
    return v

def xlsx_from_json(data: dict) -> bytes:
    wb = Workbook(); wb.remove(wb.active)
    for sh in data.get("sheets", []) or [{"name": "Sheet1", "rows": []}]:
        ws = wb.create_sheet((sh.get("name") or "Sheet")[:31])
        for i, row in enumerate(sh.get("rows", []), 1):
            for j, v in enumerate(row, 1):
                if v in ("", None): continue
                ws.cell(i, j, _num(v))     # strings starting with "=" are stored as formulas
        for ref, st in (sh.get("styles") or {}).items():
            try: _style_cell(ws[ref], st)
            except Exception: pass
        for col, w in (sh.get("colWidths") or {}).items():
            ws.column_dimensions[col].width = w
    bio = io.BytesIO(); wb.save(bio); return bio.getvalue()

def xlsx_to_json(data: bytes) -> dict:
    wb = load_workbook(io.BytesIO(data), data_only=False); sheets = []
    for ws in wb.worksheets:
        rows = [[("" if c is None else c if isinstance(c, (int, float)) else str(c)) for c in r] for r in ws.iter_rows(values_only=True)]
        styles = {}
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and c.font and c.font.bold: styles[c.coordinate] = {"bold": True}
        sheets.append({"name": ws.title, "rows": rows[:2000], "styles": styles})
    return {"sheets": sheets}

def csv_to_json(text: str, name="Sheet1") -> dict:
    return {"sheets": [{"name": name, "rows": [r for r in csv.reader(io.StringIO(text))][:5000], "styles": {}}]}

def json_to_csv(data: dict, sheet=0) -> str:
    out = io.StringIO(); w = csv.writer(out)
    for r in data["sheets"][sheet]["rows"]: w.writerow(r)
    return out.getvalue()
