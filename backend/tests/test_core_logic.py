"""Pure-logic tests: run with `pytest tests/test_core_logic.py` (no database needed)."""
import io, json
from app.documents import blocks as B, office as O
from app.documents.templates import TEMPLATES
from app.ml.resume import analyze_resume
from app.ml.jobs import match

RESUME = "Abhinn\na@b.com +91 9876543210 github.com/x\nSummary\nEducation\nB.Tech CSE\nSkills\nPython, PyTorch, SQL, Docker, Git, React\nProjects\n- Built a RAG chatbot reducing latency by 30%\n- Developed a FastAPI service with pytest tests\n- Deployed with Docker\n"

def test_docx_roundtrip_keeps_text():
    html = "<h1>Title</h1><p>Hello <strong>bold</strong> world</p><ul><li>one</li></ul><table><tr><td>a</td><td>b</td></tr></table>"
    data = B.html_to_docx(html); assert data[:2] == b"PK"
    back = B.docx_to_html(data); assert "Title" in back and "bold" in back and "<td>a</td>" in back

def test_pdf_export_is_valid_pdf():
    assert B.blocks_to_pdf(B.html_to_blocks(TEMPLATES["resume"]["content"]))[:5] == b"%PDF-"

def test_every_template_builds():
    for k, t in TEMPLATES.items():
        if t["kind"] == "docx": assert B.html_to_docx(t["content"])
        if t["kind"] == "pptx": assert O.pptx_from_json(t["content"])
        if t["kind"] == "xlsx": assert O.xlsx_from_json(t["content"])

def test_xlsx_preserves_formulas():
    data = O.xlsx_from_json({"sheets": [{"name": "S", "rows": [[1, 2, "=SUM(A1:B1)"]]}]})
    assert O.xlsx_to_json(data)["sheets"][0]["rows"][0][2] == "=SUM(A1:B1)"

def test_csv_roundtrip():
    js = O.csv_to_json("a,b\n1,2"); assert O.json_to_csv(js).strip().splitlines() == ["a,b", "1,2"]

def test_resume_score_is_explainable_and_bounded():
    r = analyze_resume(RESUME); assert 0 <= r["score"] <= 100
    assert sum(c["points"] for c in r["criteria"]) == r["score"] or abs(sum(c["points"] for c in r["criteria"]) - r["score"]) < 1
    assert "python" in r["skills"]["Programming"] and "disclaimer" in r

def test_job_match_flags_missing_skills():
    r = analyze_resume(RESUME); m = match(RESUME, r["skills"], "Need Python and Kubernetes. Preferred: Redis")
    assert "kubernetes" in m["missing"] and "python" in m["matched"] and 0 <= m["score"] <= 100
