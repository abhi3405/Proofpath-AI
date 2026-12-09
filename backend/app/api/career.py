import io, json, re, base64, httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from ..core.ratelimit import limit
from ..ai import provider as ai
from ..ml.resume import analyze_resume
from ..ml.jobs import match, ROLES
from ..ml.skills import extract_skills, top_chunks, SKILL_TO_CAT
from ..models import *
from ..services import charge, check_can_afford, InsufficientCredits, audit, get_setting
from .deps import current_user, owned

router = APIRouter()
COST = settings.COST

def ai_enabled(db): return settings.ai_configured and get_setting(db, "ai_enabled", "true") == "true"
def need_credits(db, u, feature):
    try: check_can_afford(db, u.id, COST[feature])
    except InsufficientCredits as e: raise HTTPException(402, str(e))
def spend(db, u, feature, ref, a=0, b=0):
    try: charge(db, u.id, COST[feature], feature, ref, a, b)
    except InsufficientCredits as e: raise HTTPException(402, str(e))

def sync_skills(db, uid, skills: dict, source: str):
    have = {s.name for s in db.scalars(select(UserSkill).where(UserSkill.user_id == uid))}
    for cat, names in skills.items():
        for n in names:
            if n not in have: db.add(UserSkill(user_id=uid, name=n, category=cat, source=source)); have.add(n)

# ---------------- file validation / extraction ----------------
def read_upload(f: UploadFile, allowed: set[str]) -> tuple[bytes, str]:
    ext = (f.filename or "").rsplit(".", 1)[-1].lower() if "." in (f.filename or "") else ""
    if ext not in allowed: raise HTTPException(415, f"Unsupported file type. Allowed: {', '.join(sorted(allowed))}")
    data = f.file.read(settings.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024: raise HTTPException(413, f"File larger than {settings.MAX_UPLOAD_MB} MB")
    magic = {"pdf": data[:5] == b"%PDF-", "docx": data[:2] == b"PK", "xlsx": data[:2] == b"PK", "pptx": data[:2] == b"PK"}
    if ext in magic and not magic[ext]: raise HTTPException(415, "File content does not match its extension")
    return data, ext

def extract_text(data: bytes, ext: str) -> str:
    try:
        if ext == "pdf":
            from pypdf import PdfReader
            r = PdfReader(io.BytesIO(data))
            if r.is_encrypted: raise HTTPException(422, "Encrypted PDFs are not supported")
            return "\n".join((p.extract_text() or "") for p in r.pages[:20])
        if ext == "docx":
            from docx import Document
            d = Document(io.BytesIO(data))
            return "\n".join([p.text for p in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells])
        return data.decode("utf-8", "ignore")
    except HTTPException: raise
    except Exception: raise HTTPException(422, "Could not read this file. It may be corrupted.")

# ---------------- resumes ----------------
@router.post("/resumes", dependencies=[Depends(limit("resume", 20, 60))])
def upload_resume(file: UploadFile = File(...), ai_review: bool = Form(False), u: User = Depends(current_user), db: Session = Depends(get_db)):
    data, ext = read_upload(file, {"pdf", "docx", "txt"})
    text = extract_text(data, ext).strip()
    if len(text) < 80: raise HTTPException(422, "Very little text could be extracted (scanned image PDFs need OCR, which is not included).")
    need_credits(db, u, "resume_analysis")
    result = analyze_resume(text); cost_feats = ["resume_analysis"]; a = b = 0
    if ai_review:
        if not ai_enabled(db): raise HTTPException(503, ai.AINotConfigured().args[0])
        need_credits(db, u, "resume_ai_review")
        try:
            txt, a, b = ai.complete("You are a careful technical recruiter. Give concise, honest resume feedback. Never promise ATS or hiring outcomes.",
                [{"role": "user", "content": "Give: 1) a 3-line professional summary suggestion 2) 3 improved project bullet examples based ONLY on facts in the resume.\n\nRESUME:\n" + text[:6000]}], 700)
            result["ai_review"] = txt; cost_feats.append("resume_ai_review")
        except ai.AIError as e: raise HTTPException(502, str(e))
    r = Resume(user_id=u.id, filename=(file.filename or "resume")[:200], text=text[:60000], analysis=json.dumps(result), score=result["score"])
    db.add(r); db.flush()
    for f in cost_feats: spend(db, u, f, f"resume:{r.id}:{f}", a if f == "resume_ai_review" else 0, b if f == "resume_ai_review" else 0)
    sync_skills(db, u.id, result["skills"], "resume"); audit(db, u.id, "resume_analyzed", r.filename); db.commit()
    return {"id": r.id, "filename": r.filename, **result}

@router.get("/resumes")
def list_resumes(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": r.id, "filename": r.filename, "score": r.score, "created_at": r.created_at} for r in db.scalars(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id.desc()))]

@router.get("/resumes/{rid}")
def get_resume(rid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db, Resume, rid, u); return {"id": r.id, "filename": r.filename, **json.loads(r.analysis)}

@router.delete("/resumes/{rid}")
def del_resume(rid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db, Resume, rid, u)
    for m in db.scalars(select(JobMatch).where(JobMatch.resume_id == rid)): db.delete(m)
    db.delete(r); db.commit(); return {"ok": True}

@router.get("/resumes/{rid}/report")
def resume_report(rid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db, Resume, rid, u); a = json.loads(r.analysis)
    from docx import Document
    d = Document(); d.add_heading(f"Resume Analysis: {r.filename}", 1); d.add_paragraph(f"Quality score: {a['score']}/100 (explainable criteria below)")
    d.add_heading("Score breakdown", 2)
    for c in a["criteria"]: d.add_paragraph(f"{c['criterion']}: {c['points']}/{c['max']}. {c['reason']}", style="List Bullet")
    for title, key in (("Strong points", "strong_points"), ("Weak points", "weak_points"), ("Improvements", "improvements")):
        d.add_heading(title, 2)
        for x in a[key]: d.add_paragraph(x, style="List Bullet")
    d.add_heading("Skills detected", 2)
    for cat, s in a["skills"].items(): d.add_paragraph(f"{cat}: {', '.join(s)}")
    if a.get("ai_review"): d.add_heading("AI review", 2); d.add_paragraph(a["ai_review"])
    d.add_paragraph(a["disclaimer"]); bio = io.BytesIO(); d.save(bio); bio.seek(0)
    return StreamingResponse(bio, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f'attachment; filename="resume-report-{r.id}.docx"'})

# ---------------- jobs ----------------
class MatchReq(BaseModel): resume_id: int; jd_text: str | None = Field(default=None, max_length=20000); role: str | None = None; title: str = ""

@router.get("/jobs/roles")
def roles(): return {"roles": list(ROLES), "live_jobs": "No job-listing provider is configured. Paste a job description or choose a role template."}

@router.post("/jobs/match")
def job_match(body: MatchReq, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db, Resume, body.resume_id, u)
    jd = body.jd_text or (("Required skills: " + ", ".join(ROLES[body.role])) if body.role in ROLES else "")
    if len(jd.strip()) < 20: raise HTTPException(422, "Paste a job description or choose a role")
    need_credits(db, u, "job_match")
    res = match(r.text, json.loads(r.analysis)["skills"], jd)
    jm = JobMatch(user_id=u.id, resume_id=r.id, title=(body.title or body.role or "Job description")[:200], jd_text=jd, result=json.dumps(res), score=res["score"])
    db.add(jm); db.flush(); spend(db, u, "job_match", f"job:{jm.id}"); db.commit()
    return {"id": jm.id, "title": jm.title, **res}

@router.get("/jobs/matches")
def matches(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": m.id, "title": m.title, "score": m.score, "created_at": m.created_at, **{k: json.loads(m.result)[k] for k in ("matched", "missing", "roadmap", "breakdown")}} for m in db.scalars(select(JobMatch).where(JobMatch.user_id == u.id).order_by(JobMatch.id.desc()).limit(20))]

# ---------------- skills ----------------
@router.get("/skills")
def skills(u: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(UserSkill).where(UserSkill.user_id == u.id).order_by(UserSkill.category, UserSkill.name)).all()
    prog = {p.item_key: p.done for p in db.scalars(select(RoadmapProgress).where(RoadmapProgress.user_id == u.id))}
    latest = db.scalar(select(JobMatch).where(JobMatch.user_id == u.id).order_by(JobMatch.id.desc()))
    road = json.loads(latest.result)["roadmap"] if latest else []
    for x in road: x["done"] = prog.get(x["key"], False)
    cats = {}
    for s in rows: cats.setdefault(s.category, []).append({"name": s.name, "source": s.source, "first_seen": s.first_seen})
    return {"skills": cats, "total": len(rows), "roadmap": road, "roadmap_from": latest.title if latest else None}

class Prog(BaseModel): key: str = Field(max_length=120); done: bool
@router.post("/skills/progress")
def progress(b: Prog, u: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(RoadmapProgress).where(RoadmapProgress.user_id == u.id, RoadmapProgress.item_key == b.key))
    if p: p.done = b.done
    else: db.add(RoadmapProgress(user_id=u.id, item_key=b.key, done=b.done))
    db.commit(); return {"ok": True}

# ---------------- github ----------------
class Repo(BaseModel): url: str = Field(max_length=300)
MANIFESTS = ["requirements.txt", "package.json", "pyproject.toml", "pom.xml", "build.gradle", "go.mod", "Cargo.toml"]

def gh_get(path, raw=False):
    h = {"Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json", "User-Agent": "proofpath-ai"}
    if settings.GITHUB_TOKEN: h["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    try: r = httpx.get("https://api.github.com" + path, headers=h, timeout=15)
    except httpx.HTTPError: raise HTTPException(502, "Could not reach GitHub")
    if r.status_code == 404: raise HTTPException(404, "Repository not found or not public")
    if r.status_code in (403, 429): raise HTTPException(429, "GitHub API rate limit reached. Set GITHUB_TOKEN on the server or try later")
    if r.status_code >= 400: raise HTTPException(502, f"GitHub returned {r.status_code}")
    return r.text if raw else r.json()

@router.post("/github/analyze", dependencies=[Depends(limit("gh", 10, 60))])
def github_analyze(b: Repo, u: User = Depends(current_user), db: Session = Depends(get_db)):
    m = re.match(r"^(?:https?://github\.com/)?([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", b.url.strip())
    if not m: raise HTTPException(422, "Enter a public repo URL like https://github.com/owner/repo")
    owner, name = m.groups(); need_credits(db, u, "github_analysis")
    meta = gh_get(f"/repos/{owner}/{name}"); langs = gh_get(f"/repos/{owner}/{name}/languages")
    tree = gh_get(f"/repos/{owner}/{name}/git/trees/{meta['default_branch']}?recursive=1")
    paths = [t["path"] for t in tree.get("tree", []) if t["type"] == "blob"]; low = [p.lower() for p in paths]
    try: readme = gh_get(f"/repos/{owner}/{name}/readme", raw=True)
    except HTTPException: readme = ""
    inspected = ["repository metadata", "language statistics", "file tree" + (" (truncated by GitHub)" if tree.get("truncated") else ""), "README text" if readme else "README (none found)"]
    manifest_text = ""
    for mf in MANIFESTS:
        if mf.lower() in low:
            try: manifest_text += "\n" + gh_get(f"/repos/{owner}/{name}/contents/{paths[low.index(mf.lower())]}", raw=True)[:6000]; inspected.append(mf)
            except HTTPException: pass
    sk = extract_skills(manifest_text + " " + readme + " " + " ".join(langs))
    has = lambda *k: any(any(x in p for x in k) for p in low)
    tests = has("test/", "tests/", "_test.", ".test.", "spec."); ci = has(".github/workflows"); lic = has("license"); docker = has("dockerfile")
    docs = has("docs/") or len(readme) > 1500; deps = any(mf.lower() in low for mf in MANIFESTS)
    rl = readme.lower(); sections = sum(1 for k in ("install", "usage", "feature", "screenshot", "license", "contribut", "architecture") if k in rl)
    crit = [("README quality", min(25, len(readme) // 120 + sections * 3), 25), ("Tests present", 15 if tests else 0, 15), ("Dependency management", 10 if deps else 0, 10),
            ("CI configured", 10 if ci else 0, 10), ("License", 5 if lic else 0, 5), ("Docker/reproducible setup", 5 if docker else 0, 5),
            ("Code organisation (directories)", min(15, len({p.split('/')[0] for p in paths if '/' in p}) * 3), 15), ("Documentation", 10 if docs else 0, 10), ("Size/complexity (files)", min(5, len(paths) // 10), 5)]
    score = sum(min(a, m_) for _, a, m_ in crit)
    improve = [t for t, c in (("Add automated tests", tests), ("Add CI (GitHub Actions)", ci), ("Add a LICENSE", lic), ("Document install/usage/architecture in the README", sections >= 4), ("Pin dependencies in a manifest file", deps), ("Add a Dockerfile", docker)) if not c]
    top = ", ".join(list(langs)[:3]) or "the repository's"
    result = {"repo": f"{owner}/{name}", "description": meta.get("description"), "stars": meta.get("stargazers_count"), "languages": langs, "score": score,
        "criteria": [{"criterion": n, "points": min(a, m_), "max": m_} for n, a, m_ in crit], "skills_evidence": sk, "improvements": improve,
        "inspected": inspected, "inferred_from_metadata": ["stars/forks", "language percentages (byte counts)", "directory layout"],
        "note": "Source code files were not executed. Only the items listed under 'inspected' were read.", "file_count": len(paths)}
    if ai_enabled(db):
        try:
            txt, a, b2 = ai.complete("You review GitHub projects for students. Be specific, honest, and base answers only on the facts given.",
                [{"role": "user", "content": f"Facts: {json.dumps({k: result[k] for k in ('repo','description','languages','skills_evidence','improvements')})}\nREADME excerpt:\n{readme[:2500]}\n\nGive 5 interview questions about this repo and 3 resume bullet points (no invented metrics)."}], 700)
            result["ai_interview_and_resume"] = txt; result["ai_tokens"] = [a, b2]
        except ai.AIError: result["ai_interview_and_resume"] = None
    else:
        result["template_questions"] = [f"Walk me through the architecture of {name}.", f"Why did you choose {top} for this project?", "What was the hardest bug you fixed, and how did you find it?", "How would you test and deploy this at scale?"]
        result["template_bullets"] = [f"Built {name} using {', '.join(list(langs)[:3])} ({'with automated tests' if tests else 'add tests to strengthen'})."]
        result["template_note"] = "Template suggestions (no AI provider configured)."
    ra = RepoAnalysis(user_id=u.id, url=f"{owner}/{name}", result=json.dumps(result), score=score); db.add(ra); db.flush()
    spend(db, u, "github_analysis", f"repo:{ra.id}"); sync_skills(db, u.id, sk, "github"); db.commit()
    return {"id": ra.id, **result}

@router.get("/github/analyses")
def repos(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": r.id, "url": r.url, "score": r.score, "created_at": r.created_at, **{k: json.loads(r.result).get(k) for k in ("languages", "improvements")}} for r in db.scalars(select(RepoAnalysis).where(RepoAnalysis.user_id == u.id).order_by(RepoAnalysis.id.desc()).limit(20))]

# ---------------- interviews ----------------
BANK = {
 "Python": [("Explain the difference between a list and a tuple, and when you would use each.", ["mutable", "immutable", "hash", "performance"]), ("What are decorators and how do they work?", ["function", "wrapper", "closure", "@"]), ("How does Python manage memory?", ["reference", "garbage", "counting", "heap"])],
 "Java": [("Explain the difference between an interface and an abstract class.", ["multiple", "default", "constructor", "abstract"]), ("How does garbage collection work in Java?", ["heap", "generation", "reachable", "jvm"])],
 "C and C++": [("What is the difference between a pointer and a reference?", ["null", "reassign", "address", "alias"]), ("Explain RAII.", ["constructor", "destructor", "resource", "scope"])],
 "SQL": [("Explain the difference between INNER JOIN and LEFT JOIN.", ["matching", "null", "rows", "left"]), ("What is an index and what are its trade-offs?", ["b-tree", "read", "write", "storage"]), ("What is the difference between WHERE and HAVING?", ["group", "aggregate", "filter"])],
 "DBMS": [("Explain ACID properties.", ["atomic", "consisten", "isolation", "durab"]), ("What is normalization and why is it used?", ["redundan", "anomal", "1nf", "2nf", "3nf"])],
 "Operating systems": [("What is the difference between a process and a thread?", ["memory", "shared", "context", "stack"]), ("Explain deadlock and its necessary conditions.", ["mutual", "hold", "circular", "preemption"])],
 "Computer networks": [("What happens when you type a URL in the browser?", ["dns", "tcp", "http", "tls"]), ("Explain the difference between TCP and UDP.", ["reliable", "connection", "handshake", "latency"])],
 "Data structures and algorithms": [("Explain the time complexity of searching in a hash table and why.", ["o(1)", "collision", "hash", "worst"]), ("When would you use BFS vs DFS?", ["shortest", "queue", "stack", "level"])],
 "AI and machine learning": [("Explain overfitting and three ways to reduce it.", ["regulariz", "validation", "dropout", "data", "cross"]), ("Explain precision, recall and when each matters.", ["false positive", "false negative", "f1", "threshold"])],
 "Deep learning": [("What is backpropagation?", ["gradient", "chain rule", "loss", "weights"]), ("Why do we use activation functions?", ["non-linear", "relu", "sigmoid", "gradient"])],
 "Web development": [("Explain the difference between REST and GraphQL.", ["endpoint", "query", "over-fetch", "schema"]), ("What is CORS and why does it exist?", ["origin", "browser", "header", "preflight"])],
 "HR": [("Tell me about yourself.", ["project", "skill", "learn", "goal"]), ("Describe a time you worked in a team and faced a conflict.", ["situation", "action", "result", "communicat"]), ("Why should we hire you?", ["skill", "value", "example", "learn"])],
}
BANK["Technical"] = BANK["Python"][:1] + BANK["SQL"][:1] + BANK["Data structures and algorithms"][:1] + BANK["Operating systems"][:1]
class NewInt(BaseModel): category: str; difficulty: str = "medium"; count: int = Field(default=5, ge=1, le=10); resume_id: int | None = None; jd_text: str | None = None; use_ai: bool = False

@router.get("/interviews/categories")
def cats(): return {"categories": list(BANK) + ["Resume-based", "Project-based"], "ai_available": settings.ai_configured}

@router.post("/interviews")
def new_interview(b: NewInt, u: User = Depends(current_user), db: Session = Depends(get_db)):
    mode = "rubric"; qs = []
    if b.category in ("Resume-based", "Project-based") or (b.use_ai and (b.resume_id or b.jd_text)):
        if not ai_enabled(db): raise HTTPException(503, "Resume/project-based and AI-generated interviews need an AI provider. " + ai.AINotConfigured().args[0])
        ctx = owned(db, Resume, b.resume_id, u).text[:5000] if b.resume_id else ""
        need_credits(db, u, "interview_ai_generate")
        try:
            data, a, c = ai.complete_json("You are an interviewer.", f"Create {b.count} {b.difficulty} {b.category} interview questions as JSON: [{{\"q\":\"...\",\"keywords\":[\"...\"]}}]. Base them on this resume/JD only.\nRESUME:\n{ctx}\nJD:\n{(b.jd_text or '')[:3000]}")
            qs = [{"q": str(x["q"]), "keywords": [str(k) for k in x.get("keywords", [])]} for x in data][:b.count]
        except (ai.AIError, KeyError, TypeError) as e: raise HTTPException(502, str(e))
        mode = "ai"
    else:
        pool = BANK.get(b.category)
        if not pool: raise HTTPException(422, "Unknown category")
        qs = [{"q": q, "keywords": k} for q, k in pool][:b.count]
    it = Interview(user_id=u.id, category=b.category, difficulty=b.difficulty, mode=mode, questions=json.dumps(qs)); db.add(it); db.flush()
    if mode == "ai": spend(db, u, "interview_ai_generate", f"int-gen:{it.id}", a, c)
    db.commit(); return {"id": it.id, "mode": mode, "total": len(qs), "question": qs[0]["q"], "index": 0}

class Ans(BaseModel): index: int; answer: str = Field(max_length=6000); use_ai: bool = False

def rubric(answer, kws):
    low = answer.lower(); hit = [k for k in kws if k in low]; miss = [k for k in kws if k not in low]
    words = len(answer.split()); cov = len(hit) / len(kws) if kws else 0
    score = round(100 * (0.7 * cov + 0.3 * min(1, words / 60)))
    return {"score": score, "technical": f"Covered {len(hit)}/{len(kws)} expected key points: {', '.join(hit) or 'none'}.", "missing_points": miss,
            "communication": "Answer is very short; add reasoning and an example." if words < 30 else "Good length. Structure it as definition, explanation, example.",
            "method": "Keyword-coverage rubric (not an AI judgement). It cannot judge correctness of reasoning."}

@router.post("/interviews/{iid}/answer", dependencies=[Depends(limit("ans", 60, 60))])
def answer(iid: int, b: Ans, u: User = Depends(current_user), db: Session = Depends(get_db)):
    it = owned(db, Interview, iid, u); qs = json.loads(it.questions); ans = json.loads(it.answers)
    if it.status != "active": raise HTTPException(409, "Interview already finished")
    if b.index != len(ans) or b.index >= len(qs): raise HTTPException(409, "Answer questions in order")
    q = qs[b.index]; ev = rubric(b.answer, q["keywords"]); a = c = 0
    if b.use_ai:
        if not ai_enabled(db): raise HTTPException(503, ai.AINotConfigured().args[0])
        need_credits(db, u, "interview_ai_answer")
        try:
            d, a, c = ai.complete_json("You are a strict but fair technical interviewer.", f"Question: {q['q']}\nCandidate answer: {b.answer}\nReturn JSON: {{\"score\":0-100,\"technical\":\"...\",\"communication\":\"...\",\"better_answer\":\"...\",\"follow_up\":\"...\"}}")
            ev = {**d, "score": int(d.get("score", 0)), "method": "AI evaluation (may be imperfect)"}
        except (ai.AIError, ValueError, TypeError) as e: raise HTTPException(502, str(e))
        spend(db, u, "interview_ai_answer", f"int-ans:{iid}:{b.index}", a, c)
    ans.append({"answer": b.answer, **ev}); it.answers = json.dumps(ans); done = len(ans) >= len(qs)
    db.commit(); return {"evaluation": ev, "done": done, "next_question": None if done else qs[len(ans)]["q"], "index": len(ans)}

@router.post("/interviews/{iid}/finish")
def finish(iid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    it = owned(db, Interview, iid, u); qs = json.loads(it.questions); ans = json.loads(it.answers)
    if not ans: raise HTTPException(409, "Answer at least one question first")
    avg = round(sum(a["score"] for a in ans) / len(ans))
    it.status = "done"; it.score = avg
    it.report = json.dumps({"average": avg, "answered": len(ans), "total": len(qs), "weak": [qs[i]["q"] for i, a in enumerate(ans) if a["score"] < 50],
        "per_question": [{"q": qs[i]["q"], "score": a["score"], "feedback": a.get("technical")} for i, a in enumerate(ans)]})
    db.commit(); return json.loads(it.report)

@router.get("/interviews")
def interviews(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": i.id, "category": i.category, "difficulty": i.difficulty, "mode": i.mode, "status": i.status, "score": i.score, "created_at": i.created_at} for i in db.scalars(select(Interview).where(Interview.user_id == u.id).order_by(Interview.id.desc()).limit(50))]

@router.get("/interviews/{iid}")
def interview_detail(iid: int, u: User = Depends(current_user), db: Session = Depends(get_db)):
    i = owned(db, Interview, iid, u); return {"id": i.id, "category": i.category, "questions": json.loads(i.questions), "answers": json.loads(i.answers), "report": json.loads(i.report), "status": i.status}

# ---------------- assistant (user-scoped RAG) ----------------
class Chat(BaseModel): message: str = Field(max_length=4000); conversation_id: int | None = None

@router.post("/assistant/chat", dependencies=[Depends(limit("chat", 30, 60))])
def chat(b: Chat, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if not ai_enabled(db): raise HTTPException(503, ai.AINotConfigured().args[0])
    need_credits(db, u, "assistant_message")
    docs = [(f"resume:{r.filename}", r.text) for r in db.scalars(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id.desc()).limit(3))]
    docs += [(f"repo:{r.url}", json.dumps(json.loads(r.result).get("skills_evidence", {})) + " " + " ".join(json.loads(r.result).get("improvements", []))) for r in db.scalars(select(RepoAnalysis).where(RepoAnalysis.user_id == u.id).limit(5))]
    docs += [("skills", ", ".join(s.name for s in db.scalars(select(UserSkill).where(UserSkill.user_id == u.id))))]
    ctx = "\n---\n".join(f"[{s}] {c}" for s, c in top_chunks(b.message, docs, 4)) or "(no stored profile data matched)"
    conv = db.get(Conversation, b.conversation_id) if b.conversation_id else None
    if conv and conv.user_id != u.id: raise HTTPException(404, "Not found")
    if not conv: conv = Conversation(user_id=u.id); db.add(conv); db.flush()
    msgs = json.loads(conv.messages)[-8:] + [{"role": "user", "content": b.message}]
    try: text, a, c = ai.complete("You are ProofPath's career assistant for a student. Use the CONTEXT about this user when relevant; say when you lack information. Never guarantee jobs or ATS results.\nCONTEXT:\n" + ctx, msgs, 700)
    except ai.AIError as e: raise HTTPException(502, str(e))
    conv.messages = json.dumps((json.loads(conv.messages) + [{"role": "user", "content": b.message}, {"role": "assistant", "content": text}])[-40:])
    spend(db, u, "assistant_message", f"chat:{conv.id}:{len(conv.messages)}", a, c); db.commit()
    return {"conversation_id": conv.id, "reply": text}
