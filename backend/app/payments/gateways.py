"""Razorpay + Stripe. Credits are granted ONLY by fulfil(), which runs only after server-side verification."""
import hmac, hashlib, json, datetime as dt, httpx
from sqlalchemy import update
from sqlalchemy.orm import Session
from fastapi import HTTPException
from ..core.config import settings
from ..core.security import utcnow
from ..models import Payment, Plan, User, WebhookEvent
from ..services import grant, audit
from sqlalchemy.exc import IntegrityError

# ---------- Razorpay ----------
def razorpay_create_order(amount: int, receipt: str) -> dict:
    try:
        r = httpx.post("https://api.razorpay.com/v1/orders", auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET), timeout=20,
                       json={"amount": amount, "currency": "INR", "receipt": receipt, "payment_capture": 1})
    except httpx.HTTPError as e:
        raise HTTPException(502, f"Could not reach Razorpay: {type(e).__name__}")
    if r.status_code >= 400:
        try: msg = r.json().get("error", {}).get("description", "")
        except Exception: msg = ""
        raise HTTPException(502, f"Razorpay order creation failed (HTTP {r.status_code}): {msg or 'no details given'}")
    return r.json()

def razorpay_verify_signature(order_id: str, payment_id: str, signature: str) -> bool:
    exp = hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(exp, signature or "")

def razorpay_verify_webhook(raw: bytes, signature: str) -> bool:
    if not settings.RAZORPAY_WEBHOOK_SECRET: return False
    exp = hmac.new(settings.RAZORPAY_WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(exp, signature or "")

def razorpay_fetch_payment(payment_id: str) -> dict:
    r = httpx.get(f"https://api.razorpay.com/v1/payments/{payment_id}", auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET), timeout=20)
    if r.status_code >= 400: raise HTTPException(502, "Could not confirm payment with Razorpay")
    return r.json()

# ---------- Stripe ----------
def stripe_create_session(plan: Plan, payment_ref: str, user: User) -> dict:
    import stripe
    stripe.api_key = settings.STRIPE_SECRET_KEY
    cur, amt = ("usd", plan.price_usd_cents) if plan.price_usd_cents else ("inr", plan.price_inr_paise)
    s = stripe.checkout.Session.create(mode="payment", customer_email=user.email, client_reference_id=payment_ref,
        line_items=[{"quantity": 1, "price_data": {"currency": cur, "unit_amount": amt, "product_data": {"name": f"ProofPath AI: {plan.name}"}}}],
        success_url=f"{settings.FRONTEND_URL}/payments?status=success", cancel_url=f"{settings.FRONTEND_URL}/pricing?status=cancelled")
    return {"id": s.id, "url": s.url, "currency": cur.upper(), "amount": amt}

def stripe_parse_event(raw: bytes, sig: str):
    import stripe
    return stripe.Webhook.construct_event(raw, sig, settings.STRIPE_WEBHOOK_SECRET)

# ---------- Fulfilment (idempotent) ----------
def fulfil(db: Session, payment: Payment, provider_payment_id: str) -> bool:
    """pending -> paid exactly once, then credit wallet. Safe against duplicate calls/webhooks/races."""
    res = db.execute(update(Payment).where(Payment.id == payment.id, Payment.status == "pending")
                     .values(status="paid", provider_payment_id=provider_payment_id))
    if res.rowcount != 1: return False  # already processed
    plan = db.get(Plan, payment.plan_id); user = db.get(User, payment.user_id)
    grant(db, user.id, plan.credits, "purchase", f"{plan.name} ({payment.provider})", f"payment:{payment.id}")
    if plan.kind == "subscription":
        base = user.plan_expires_at if user.plan_expires_at and user.plan_expires_at > utcnow() and user.plan == plan.id else utcnow()
        user.plan = plan.id; user.plan_expires_at = base + dt.timedelta(days=30)
    audit(db, user.id, "payment_paid", f"{payment.provider} {payment.id} {plan.id}")
    return True

def record_webhook(db: Session, provider: str, event_id: str) -> bool:
    """False if this event id was already processed."""
    try:
        with db.begin_nested():
            db.add(WebhookEvent(provider=provider, event_id=event_id)); db.flush()
        return True
    except IntegrityError:
        return False
