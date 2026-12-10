"""Career Evidence Report download. Free (no credits): it only summarises data already in the account."""
import json
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import utcnow
from ..documents.report import build_report_pdf
from ..models import *
from .dashboard_admin import readiness
from .deps import current_user

router = APIRouter()

@router.get("/career/report")
def career_report(u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = db.scalar(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id.desc()))
    skills = {}
    for s in db.scalars(select(UserSkill).where(UserSkill.user_id == u.id).order_by(UserSkill.category, UserSkill.name)):
        skills.setdefault(s.category, []).append({"name": s.name, "source": s.source})
    repos = [{"repo": x.url, "score": x.score, "languages": list(json.loads(x.result).get("languages", {}))} for x in db.scalars(select(RepoAnalysis).where(RepoAnalysis.user_id == u.id).order_by(RepoAnalysis.id.desc()).limit(8))]
    ivs = [{"date": i.created_at.date().isoformat(), "category": i.category, "score": i.score} for i in db.scalars(select(Interview).where(Interview.user_id == u.id, Interview.score.is_not(None)).order_by(Interview.id.desc()).limit(10))]
    ms = [{"title": m.title, "score": m.score} for m in db.scalars(select(JobMatch).where(JobMatch.user_id == u.id).order_by(JobMatch.id.desc()).limit(6))]
    pdf = build_report_pdf({"name": u.name, "generated": utcnow().strftime("%d %b %Y"), "readiness": readiness(db, u.id),
        "resume": {"filename": r.filename, "score": r.score, "date": r.created_at.date().isoformat()} if r else None, "skills": skills, "repos": repos, "interviews": ivs, "matches": ms})
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="career-evidence-report.pdf"'})
