import json, logging, uuid, time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text, select
from .core.config import settings
from .core.db import Base, engine, SessionLocal
from . import models
from .models import Plan
from .api import account, career, studio, dashboard_admin, tools

logging.basicConfig(level=logging.INFO, format='{"t":"%(asctime)s","lvl":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}')
log = logging.getLogger("proofpath")

BANNER = r"""
  ____                  __ ____       _   _        _    ___
 |  _ \ _ __ ___   ___ / _|  _ \ __ _| |_| |__    / \  |_ _|
 | |_) | '__/ _ \ / _ \ |_| |_) / _` | __| '_ \  / _ \  | |
 |  __/| | | (_) | (_) |  _|  __/ (_| | |_| | | |/ ___ \ | |
 |_|   |_|  \___/ \___/|_| |_|   \__,_|\__|_| |_/_/   \_\___|
  Your Skills. Your Evidence. Your Future.
  [India] Developed and integrated in India by Abhinn
"""

def seed(db):
    defaults = [
      Plan(id="free", name="Free", kind="free", price_inr_paise=0, credits=settings.FREE_SIGNUP_CREDITS, features=json.dumps(["30 starting AI credits", "Basic resume analysis", "Basic GitHub analysis", "Limited mock interviews", "All ProofPath Studio tools: free forever"])),
      Plan(id="pro", name="Pro", kind="subscription", price_inr_paise=19900, credits=500, features=json.dumps(["500 AI credits / 30 days", "Advanced resume analysis", "More mock interviews", "Advanced job matching", "Personalised roadmap", "Studio: free"])),
      Plan(id="premium", name="Premium", kind="subscription", price_inr_paise=39900, credits=1200, features=json.dumps(["1,200 AI credits / 30 days", "Everything in Pro", "Higher usage limits", "Career analytics", "Studio: free"])),
      Plan(id="pack-100", name="100 credits", kind="package", price_inr_paise=9900, credits=100, features=json.dumps(["One-time pack"])),
      Plan(id="pack-300", name="300 credits", kind="package", price_inr_paise=24900, credits=300, features=json.dumps(["One-time pack"]))]
    for p in defaults:
        if not db.get(Plan, p.id): db.add(p)
    db.commit()

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)    # dev convenience; production should run `alembic upgrade head`
    with SessionLocal() as db: seed(db)
    print(BANNER); log.info("AI provider configured: %s | Razorpay: %s | Stripe: %s", settings.ai_configured, settings.razorpay_ready, settings.stripe_ready)
    yield

app = FastAPI(title="ProofPath AI API", version="1.0.0", lifespan=lifespan,
    description=f"**{settings.TAGLINE}**\n\n[India] *{settings.CREDIT_LINE}*\n\nProofPath Studio endpoints (/documents, /pdf, /conversions) are free and never consume credits.")
app.add_middleware(CORSMiddleware, allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def trace(request: Request, call_next):
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]; t = time.time()
    try: resp = await call_next(request)
    except Exception:
        log.exception("unhandled error rid=%s path=%s", rid, request.url.path)
        return JSONResponse({"detail": "Internal server error", "request_id": rid}, status_code=500)
    resp.headers["x-request-id"] = rid; resp.headers["x-built-by"] = "Abhinn (India)"
    resp.headers["x-content-type-options"] = "nosniff"; resp.headers["x-frame-options"] = "DENY"; resp.headers["referrer-policy"] = "no-referrer"
    log.info("rid=%s %s %s %s %.0fms", rid, request.method, request.url.path, resp.status_code, (time.time() - t) * 1000); return resp

for r in (account.router, career.router, studio.router, tools.router, dashboard_admin.router): app.include_router(r, prefix="/api")

@app.get("/api/health")
def health():
    ok = True
    try:
        with engine.connect() as c: c.execute(text("select 1"))
    except Exception: ok = False
    return {"status": "ok" if ok else "degraded", "database": ok, "ai_configured": settings.ai_configured, "razorpay": settings.razorpay_ready, "stripe": settings.stripe_ready,
            "libreoffice": bool(studio.SOFFICE), "app": settings.APP_NAME, "credit": settings.CREDIT_LINE}
