import json, datetime as dt
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from ..core.security import utcnow
from ..models import *
from ..services import balance, audit, grant, get_setting, set_setting
from .deps import current_user, admin_user

router = APIRouter()

def readiness(db: Session, uid: int) -> dict:
    W = settings.READINESS_WEIGHTS
    r = db.scalar(select(Resume).where(Resume.user_id == uid).order_by(Resume.id.desc()))
    n_sk = db.scalar(select(func.count()).select_from(UserSkill).where(UserSkill.user_id == uid)) or 0
    iv = db.scalar(select(func.avg(Interview.score)).where(Interview.user_id == uid, Interview.score.is_not(None)))
    rp = db.scalar(select(func.avg(RepoAnalysis.score)).where(RepoAnalysis.user_id == uid))
    parts = {"resume": (r.score if r else None, "latest resume score"), "skills": (min(100, n_sk * 5) if n_sk else None, f"{n_sk} detected skills (20 skills = 100)"),
             "interviews": (round(iv) if iv is not None else None, "average finished-interview score"), "projects": (round(rp) if rp is not None else None, "average GitHub analysis score")}
    items, total = [], 0
    for k, (v, why) in parts.items():
        pts = (v or 0) * W[k] / 100; total += pts
        items.append({"component": k, "value": v, "weight": W[k], "points": round(pts, 1), "basis": why if v is not None else "no data yet"})
    return {"score": round(total), "components": items, "disclaimer": "A readiness score summarises your recorded activity with the weights shown. It is not a prediction of employability."}

@router.get("/dashboard")
def dashboard(u: User = Depends(current_user), db: Session = Depends(get_db)):
    month = utcnow().replace(day=1, hour=0, minute=0, second=0)
    used = db.scalar(select(func.coalesce(func.sum(AiUsage.credits), 0)).where(AiUsage.user_id == u.id, AiUsage.created_at >= month))
    last_r = db.scalar(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id.desc()))
    repos = db.scalars(select(RepoAnalysis).where(RepoAnalysis.user_id == u.id).order_by(RepoAnalysis.id.desc()).limit(3)).all()
    ivs = db.scalars(select(Interview).where(Interview.user_id == u.id).order_by(Interview.id.desc()).limit(10)).all()
    cats = db.execute(select(UserSkill.category, func.count()).where(UserSkill.user_id == u.id).group_by(UserSkill.category)).all()
    acts = db.scalars(select(AuditLog).where(AuditLog.user_id == u.id).order_by(AuditLog.id.desc()).limit(8)).all()
    docs = db.scalar(select(func.count()).select_from(Document).where(Document.user_id == u.id))
    n_jobs = db.scalar(select(func.count()).select_from(JobMatch).where(JobMatch.user_id == u.id)) or 0
    checklist = [
        {"key": "verify", "label": "Verify your email", "done": bool(u.verified), "to": None},
        {"key": "resume", "label": "Upload and analyze your resume", "done": last_r is not None, "to": "/resume"},
        {"key": "job", "label": "Compare your resume with a job description", "done": n_jobs > 0, "to": "/jobs"},
        {"key": "github", "label": "Analyze a GitHub project", "done": len(repos) > 0, "to": "/github"},
        {"key": "interview", "label": "Finish a mock interview", "done": any(i.score is not None for i in ivs), "to": "/interview"},
        {"key": "studio", "label": "Create a document in ProofPath Studio", "done": (docs or 0) > 0, "to": "/studio/new"}]
    return {"checklist": checklist, "user": {"name": u.name, "plan": u.plan}, "credits": {"balance": balance(db, u.id), "used_this_month": int(used or 0)},
            "readiness": readiness(db, u.id),
            "resume": {"score": last_r.score, "filename": last_r.filename, "id": last_r.id} if last_r else None,
            "repos": [{"url": r.url, "score": r.score} for r in repos],
            "interviews": [{"id": i.id, "category": i.category, "score": i.score, "date": i.created_at} for i in ivs if i.score is not None],
            "skills_by_category": [{"category": c, "count": n} for c, n in cats],
            "activities": [{"action": a.action, "detail": a.detail, "at": a.created_at} for a in acts],
            "studio": {"documents": docs, "note": "ProofPath Studio is free and never uses credits."},
            "ai_configured": settings.ai_configured}

@router.get("/career/analytics")
def analytics(u: User = Depends(current_user), db: Session = Depends(get_db)):
    resumes = db.scalars(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id)).all()
    ivs = db.scalars(select(Interview).where(Interview.user_id == u.id, Interview.score.is_not(None)).order_by(Interview.id)).all()
    matches = db.scalars(select(JobMatch).where(JobMatch.user_id == u.id).order_by(JobMatch.id)).all()
    return {"readiness": readiness(db, u.id), "resume_trend": [{"date": r.created_at.date().isoformat(), "score": r.score} for r in resumes],
            "interview_trend": [{"date": i.created_at.date().isoformat(), "score": i.score, "category": i.category} for i in ivs],
            "job_fit": [{"title": m.title, "score": m.score} for m in matches[-10:]]}

# ---------------- admin ----------------
@router.get("/admin/stats")
def stats(a: User = Depends(admin_user), db: Session = Depends(get_db)):
    week = utcnow() - dt.timedelta(days=7)
    return {"users": db.scalar(select(func.count()).select_from(User)), "active_7d": db.scalar(select(func.count(func.distinct(AuditLog.user_id))).where(AuditLog.created_at >= week, AuditLog.action == "login")),
            "plans": dict(db.execute(select(User.plan, func.count()).group_by(User.plan)).all()),
            "ai_calls": db.scalar(select(func.count()).select_from(AiUsage)), "credits_spent": int(db.scalar(select(func.coalesce(func.sum(AiUsage.credits), 0)))),
            "tokens": {"in": int(db.scalar(select(func.coalesce(func.sum(AiUsage.tokens_in), 0)))), "out": int(db.scalar(select(func.coalesce(func.sum(AiUsage.tokens_out), 0))))},
            "revenue_paid": [{"currency": c, "amount": (s or 0) / 100} for c, s in db.execute(select(Payment.currency, func.sum(Payment.amount_minor)).where(Payment.status == "paid").group_by(Payment.currency))],
            "payments_failed": db.scalar(select(func.count()).select_from(Payment).where(Payment.status == "failed")),
            "providers": {"ai": settings.AI_PROVIDER or "none", "ai_configured": settings.ai_configured, "ai_enabled": get_setting(db, "ai_enabled", "true") == "true", "razorpay": settings.razorpay_ready, "stripe": settings.stripe_ready, "payment_environment": settings.PAYMENT_ENVIRONMENT},
            "health": {"database": "ok"}}

@router.get("/admin/users")
def users(a: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [{"id": x.id, "email": x.email, "name": x.name, "role": x.role, "plan": x.plan, "verified": x.verified, "credits": balance(db, x.id), "created_at": x.created_at} for x in db.scalars(select(User).order_by(User.id.desc()).limit(200))]

class UserPatch(BaseModel): role: str | None = None; plan: str | None = None; add_credits: int | None = None
@router.patch("/admin/users/{uid}")
def patch_user(uid: int, b: UserPatch, a: User = Depends(admin_user), db: Session = Depends(get_db)):
    x = db.get(User, uid)
    if not x: raise HTTPException(404, "Not found")
    if b.role in ("user", "admin"): x.role = b.role
    if b.plan: x.plan = b.plan
    if b.add_credits: grant(db, uid, b.add_credits, "admin", f"Admin grant by {a.email}", f"admin:{uid}:{utcnow().timestamp()}")
    audit(db, a.id, "admin_patch_user", f"{uid} {b.model_dump_json()}"); db.commit(); return {"ok": True}

@router.get("/admin/payments")
def admin_payments(a: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [{"id": p.id, "user_id": p.user_id, "provider": p.provider, "plan_id": p.plan_id, "amount": p.amount_minor / 100, "currency": p.currency, "status": p.status, "created_at": p.created_at} for p in db.scalars(select(Payment).order_by(Payment.id.desc()).limit(200))]

class PlanPut(BaseModel): name: str; kind: str; price_inr: float; price_usd: float = 0; credits: int; features: list[str] = []; active: bool = True
@router.put("/admin/plans/{pid}")
def put_plan(pid: str, b: PlanPut, a: User = Depends(admin_user), db: Session = Depends(get_db)):
    p = db.get(Plan, pid) or Plan(id=pid); p.name, p.kind, p.credits, p.active = b.name, b.kind, b.credits, b.active
    p.price_inr_paise, p.price_usd_cents, p.features = round(b.price_inr * 100), round(b.price_usd * 100), json.dumps(b.features)
    db.add(p); audit(db, a.id, "admin_plan", pid); db.commit(); return {"ok": True}

class Toggle(BaseModel): ai_enabled: bool
@router.put("/admin/settings")
def put_settings(b: Toggle, a: User = Depends(admin_user), db: Session = Depends(get_db)):
    set_setting(db, "ai_enabled", "true" if b.ai_enabled else "false"); audit(db, a.id, "admin_setting", f"ai_enabled={b.ai_enabled}"); db.commit(); return {"ok": True}

@router.get("/admin/logs")
def logs(a: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [{"id": l.id, "user_id": l.user_id, "action": l.action, "detail": l.detail, "at": l.created_at} for l in db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(150))]
