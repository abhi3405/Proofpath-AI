import json, datetime as dt, jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..core.config import settings
from ..core.db import get_db
from ..core.mailer import send_mail
from ..core.ratelimit import limit
from ..core import security as sec
from ..models import *
from ..services import grant, audit, balance, ensure_wallet
from ..payments import gateways as gw
from .deps import current_user

router = APIRouter()

class Reg(BaseModel):
    email: EmailStr; password: str = Field(min_length=8, max_length=128); name: str = Field(default="", max_length=120)
class Login(BaseModel): email: EmailStr; password: str
class Refresh(BaseModel): refresh_token: str

def issue(db, user):
    raw, h = sec.new_refresh_token()
    db.add(RefreshToken(user_id=user.id, token_hash=h, expires_at=sec.utcnow() + dt.timedelta(days=settings.REFRESH_DAYS)))
    return {"access_token": sec.make_token(user.id, "access", settings.ACCESS_MINUTES), "refresh_token": raw, "token_type": "bearer"}

def public_user(u: User):
    return {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "plan": u.plan, "verified": u.verified,
            "plan_expires_at": u.plan_expires_at, "preferences": json.loads(u.preferences or "{}"), "created_at": u.created_at}

# ---------------- auth ----------------
@router.post("/auth/register", dependencies=[Depends(limit("auth", 10, 60))])
def register(body: Reg, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)): raise HTTPException(409, "An account with this email already exists")
    u = User(email=email, name=body.name or email.split("@")[0], password_hash=sec.hash_password(body.password),
             role="admin" if settings.ADMIN_EMAIL and email == settings.ADMIN_EMAIL else "user")
    db.add(u); db.flush(); ensure_wallet(db, u.id)
    grant(db, u.id, settings.FREE_SIGNUP_CREDITS, "signup", "Welcome credits", f"signup:{u.id}")
    tok = sec.make_token(u.id, "verify", 60 * 24)
    send_mail(email, "Verify your ProofPath AI email", f"Open this link to verify: {settings.FRONTEND_URL}/verify?token={tok}")
    audit(db, u.id, "register"); out = issue(db, u); db.commit(); return out

@router.post("/auth/login", dependencies=[Depends(limit("auth", 10, 60))])
def login(body: Login, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not sec.verify_password(body.password, u.password_hash): raise HTTPException(401, "Incorrect email or password")
    audit(db, u.id, "login"); out = issue(db, u); db.commit(); return out

@router.post("/auth/refresh")
def refresh(body: Refresh, db: Session = Depends(get_db)):
    rt = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == sec.hash_refresh(body.refresh_token)))
    if not rt: raise HTTPException(401, "Invalid refresh token")
    if rt.revoked:  # reuse of a rotated token => assume theft, revoke every session
        for t in db.scalars(select(RefreshToken).where(RefreshToken.user_id == rt.user_id)): t.revoked = True
        db.commit(); raise HTTPException(401, "Session revoked. Please log in again")
    if rt.expires_at < sec.utcnow(): raise HTTPException(401, "Session expired")
    rt.revoked = True; u = db.get(User, rt.user_id); out = issue(db, u); db.commit(); return out

@router.post("/auth/logout")
def logout(body: Refresh, db: Session = Depends(get_db)):
    rt = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == sec.hash_refresh(body.refresh_token)))
    if rt: rt.revoked = True; db.commit()
    return {"ok": True}

@router.post("/auth/resend-verification", dependencies=[Depends(limit("resend", 3, 600))])
def resend_verification(u: User = Depends(current_user)):
    if u.verified: return {"ok": True, "already_verified": True, "delivered": True}
    tok = sec.make_token(u.id, "verify", 60 * 24)
    delivered = send_mail(u.email, "Verify your ProofPath AI email", f"Open this link to verify: {settings.FRONTEND_URL}/verify?token={tok}")
    return {"ok": True, "delivered": delivered}

class TokenBody(BaseModel): token: str
@router.post("/auth/verify-email")
def verify_email(body: TokenBody, db: Session = Depends(get_db)):
    try: uid = sec.decode_token(body.token, "verify")
    except jwt.PyJWTError: raise HTTPException(400, "Invalid or expired link")
    u = db.get(User, uid); u.verified = True; db.commit(); return {"ok": True}

class Forgot(BaseModel): email: EmailStr
@router.post("/auth/forgot-password", dependencies=[Depends(limit("forgot", 5, 60))])
def forgot(body: Forgot, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if u: send_mail(u.email, "Reset your ProofPath AI password", f"Reset link (valid 30 min): {settings.FRONTEND_URL}/reset?token={sec.make_token(u.id, 'reset', 30)}")
    return {"ok": True, "message": "If that email exists, a reset link has been sent."}

class Reset(BaseModel): token: str; password: str = Field(min_length=8, max_length=128)
@router.post("/auth/reset-password")
def reset(body: Reset, db: Session = Depends(get_db)):
    try: uid = sec.decode_token(body.token, "reset")
    except jwt.PyJWTError: raise HTTPException(400, "Invalid or expired link")
    u = db.get(User, uid); u.password_hash = sec.hash_password(body.password)
    for t in db.scalars(select(RefreshToken).where(RefreshToken.user_id == uid)): t.revoked = True
    audit(db, uid, "password_reset"); db.commit(); return {"ok": True}

# ---------------- users ----------------
@router.get("/users/me")
def me(u: User = Depends(current_user)): return public_user(u)

class Patch(BaseModel): name: str | None = Field(default=None, max_length=120); preferences: dict | None = None
@router.patch("/users/me")
def patch_me(body: Patch, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.name is not None: u.name = body.name
    if body.preferences is not None: u.preferences = json.dumps(body.preferences)[:4000]
    db.commit(); return public_user(u)

class Delete(BaseModel): password: str
@router.delete("/users/me")
def delete_me(body: Delete, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if not sec.verify_password(body.password, u.password_hash): raise HTTPException(403, "Password incorrect")
    import shutil, os
    shutil.rmtree(os.path.join(settings.STORAGE_DIR, str(u.id)), ignore_errors=True)
    for m in (RefreshToken, Wallet, CreditTx, AiUsage, Document, Conversion, Resume, JobMatch, RepoAnalysis, Interview, UserSkill, RoadmapProgress, Conversation, Payment):
        for row in db.scalars(select(m).where(m.user_id == u.id)): db.delete(row)
    db.flush()
    db.delete(u); db.commit(); return {"ok": True}

@router.get("/users/me/export")
def export_me(u: User = Depends(current_user), db: Session = Depends(get_db)):
    def rows(m, cols): return [{c: str(getattr(r, c)) for c in cols} for r in db.scalars(select(m).where(m.user_id == u.id))]
    return {"user": public_user(u), "credits": rows(CreditTx, ["amount", "kind", "reason", "created_at"]),
            "documents": rows(Document, ["title", "kind", "folder", "created_at"]), "resumes": rows(Resume, ["filename", "score", "created_at"]),
            "interviews": rows(Interview, ["category", "difficulty", "score", "created_at"]), "payments": rows(Payment, ["provider", "plan_id", "amount_minor", "currency", "status", "created_at"])}

# ---------------- credits, plans, payments ----------------
def plan_dict(p: Plan): return {"id": p.id, "name": p.name, "kind": p.kind, "price_inr": p.price_inr_paise / 100, "price_usd": p.price_usd_cents / 100, "credits": p.credits, "features": json.loads(p.features)}

@router.get("/credits/plans")
def plans(db: Session = Depends(get_db)):
    return {"plans": [plan_dict(p) for p in db.scalars(select(Plan).where(Plan.active == True).order_by(Plan.price_inr_paise))],
            "gateways": {"razorpay": settings.razorpay_ready, "stripe": settings.stripe_ready, "environment": settings.PAYMENT_ENVIRONMENT},
            "studio_note": "ProofPath Studio is free for every registered user and never consumes credits.",
            "costs": settings.COST}

@router.get("/credits")
def credits(u: User = Depends(current_user), db: Session = Depends(get_db)):
    txs = db.scalars(select(CreditTx).where(CreditTx.user_id == u.id).order_by(CreditTx.id.desc()).limit(100))
    usage = db.execute(select(AiUsage.feature, func.sum(AiUsage.credits), func.count()).where(AiUsage.user_id == u.id).group_by(AiUsage.feature)).all()
    return {"balance": balance(db, u.id), "transactions": [{"id": t.id, "amount": t.amount, "balance_after": t.balance_after, "kind": t.kind, "reason": t.reason, "created_at": t.created_at} for t in txs],
            "usage_by_feature": [{"feature": f, "credits": int(c or 0), "calls": n} for f, c, n in usage]}

@router.get("/payments")
def payment_history(u: User = Depends(current_user), db: Session = Depends(get_db)):
    ps = db.scalars(select(Payment).where(Payment.user_id == u.id).order_by(Payment.id.desc()).limit(100))
    return [{"id": p.id, "provider": p.provider, "plan_id": p.plan_id, "amount": p.amount_minor / 100, "currency": p.currency, "status": p.status, "created_at": p.created_at} for p in ps]

@router.get("/subscriptions/me")
def my_sub(u: User = Depends(current_user)):
    active = bool(u.plan_expires_at and u.plan_expires_at > sec.utcnow())
    return {"plan": u.plan if active or u.plan == "free" else "free", "expires_at": u.plan_expires_at, "active": active,
            "note": "Plans are 30-day passes bought through Checkout; they do not auto-renew."}

class Order(BaseModel): plan_id: str; provider: str
@router.post("/payments/create-order")
def create_order(body: Order, u: User = Depends(current_user), db: Session = Depends(get_db)):
    plan = db.get(Plan, body.plan_id)
    if not plan or not plan.active or plan.kind == "free": raise HTTPException(404, "Plan not available")
    if body.provider == "razorpay":
        if not settings.razorpay_ready: raise HTTPException(503, "Razorpay is not configured on this server")
        p = Payment(user_id=u.id, plan_id=plan.id, provider="razorpay", amount_minor=plan.price_inr_paise, currency="INR", provider_order_id=f"tmp-{sec.secrets.token_hex(8)}")
        db.add(p); db.flush()
        o = gw.razorpay_create_order(plan.price_inr_paise, f"pp-{p.id}"); p.provider_order_id = o["id"]; db.commit()
        return {"provider": "razorpay", "key_id": settings.RAZORPAY_KEY_ID, "order_id": o["id"], "amount": plan.price_inr_paise, "currency": "INR", "name": "ProofPath AI", "description": plan.name}
    if body.provider == "stripe":
        if not settings.stripe_ready: raise HTTPException(503, "Stripe is not configured on this server")
        cur, amt = ("USD", plan.price_usd_cents) if plan.price_usd_cents else ("INR", plan.price_inr_paise)
        p = Payment(user_id=u.id, plan_id=plan.id, provider="stripe", amount_minor=amt, currency=cur, provider_order_id=f"tmp-{sec.secrets.token_hex(8)}")
        db.add(p); db.flush()
        s = gw.stripe_create_session(plan, str(p.id), u); p.provider_order_id = s["id"]; db.commit()
        return {"provider": "stripe", "checkout_url": s["url"]}
    raise HTTPException(400, "Unknown provider")

class RzpVerify(BaseModel): order_id: str; payment_id: str; signature: str
@router.post("/payments/razorpay/verify")
def rzp_verify(body: RzpVerify, u: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.scalar(select(Payment).where(Payment.provider == "razorpay", Payment.provider_order_id == body.order_id, Payment.user_id == u.id))
    if not p: raise HTTPException(404, "Order not found")
    if not gw.razorpay_verify_signature(body.order_id, body.payment_id, body.signature): raise HTTPException(400, "Invalid payment signature")
    info = gw.razorpay_fetch_payment(body.payment_id)           # confirm real amount/currency/status with Razorpay
    if info.get("status") != "captured" or info.get("amount") != p.amount_minor or info.get("currency") != p.currency or info.get("order_id") != body.order_id:
        raise HTTPException(400, "Payment not confirmed")
    done = gw.fulfil(db, p, body.payment_id); db.commit(); return {"ok": True, "credited": done}

@router.post("/payments/razorpay/webhook")
async def rzp_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    if not gw.razorpay_verify_webhook(raw, request.headers.get("x-razorpay-signature", "")): raise HTTPException(400, "Bad signature")
    ev = json.loads(raw); eid = request.headers.get("x-razorpay-event-id") or ev.get("payload", {}).get("payment", {}).get("entity", {}).get("id", "") + ev.get("event", "")
    if not gw.record_webhook(db, "razorpay", eid): db.commit(); return {"ok": True, "duplicate": True}
    if ev.get("event") in ("payment.captured", "order.paid"):
        ent = ev["payload"]["payment"]["entity"]
        p = db.scalar(select(Payment).where(Payment.provider == "razorpay", Payment.provider_order_id == ent.get("order_id")))
        if p and ent.get("amount") == p.amount_minor and ent.get("currency") == p.currency: gw.fulfil(db, p, ent["id"])
    elif ev.get("event") == "payment.failed":
        ent = ev["payload"]["payment"]["entity"]
        p = db.scalar(select(Payment).where(Payment.provider == "razorpay", Payment.provider_order_id == ent.get("order_id")))
        if p and p.status == "pending": p.status = "failed"
    db.commit(); return {"ok": True}

@router.post("/payments/stripe/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    raw = await request.body()
    try: ev = gw.stripe_parse_event(raw, request.headers.get("stripe-signature", ""))
    except Exception: raise HTTPException(400, "Bad signature")
    if not gw.record_webhook(db, "stripe", ev["id"]): db.commit(); return {"ok": True, "duplicate": True}
    obj = ev["data"]["object"]
    if ev["type"] in ("checkout.session.completed", "checkout.session.async_payment_succeeded") and obj.get("payment_status") == "paid":
        p = db.scalar(select(Payment).where(Payment.provider == "stripe", Payment.provider_order_id == obj["id"]))
        if p and obj.get("amount_total") == p.amount_minor and obj.get("currency", "").upper() == p.currency: gw.fulfil(db, p, obj.get("payment_intent") or obj["id"])
    elif ev["type"] in ("checkout.session.expired", "checkout.session.async_payment_failed"):
        p = db.scalar(select(Payment).where(Payment.provider == "stripe", Payment.provider_order_id == obj["id"]))
        if p and p.status == "pending": p.status = "failed"
    db.commit(); return {"ok": True}
