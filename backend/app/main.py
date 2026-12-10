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
from .services import get_setting, set_setting
from .api import account, career, studio, dashboard_admin, tools, support, report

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
    def pack(pid, credits, rupees, extra):
        return Plan(id=pid, name=f"{credits} credits", kind="package", price_inr_paise=rupees * 100, credits=credits,
                    features=json.dumps([f"{credits} AI credits, one-time purchase", extra, "Credits do not expire", "ProofPath Studio stays free"]))
    defaults = [
      Plan(id="free", name="Free", kind="free", price_inr_paise=0, credits=settings.FREE_SIGNUP_CREDITS, features=json.dumps(["30 starting AI credits", "Basic resume analysis", "Basic GitHub analysis", "Limited mock interviews", "All ProofPath Studio tools: free forever"])),
      pack("topup-300", 300, 19, "Great for trying every AI tool"),
      pack("topup-520", 520, 36, "Resume, GitHub and interview practice"),
      pack("topup-700", 700, 45, "Extended interview preparation"),
      pack("topup-1200", 1200, 149, "Best for heavy daily use")]
    for p in defaults:
        if not db.get(Plan, p.id): db.add(p)
    # One-time pricing update: retire the old plans (runs once; later admin edits are never overwritten)
    if get_setting(db, "pricing_v2", "") != "done":
        for pid in ("pro", "premium", "pack-100", "pack-300"):
            old = db.get(Plan, pid)
            if old: old.active = False
        set_setting(db, "pricing_v2", "done")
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

for r in (account.router, career.router, studio.router, tools.router, support.router, report.router, dashboard_admin.router): app.include_router(r, prefix="/api")

@app.get("/api/health")
def health():
    ok = True
    try:
        with engine.connect() as c: c.execute(text("select 1"))
    except Exception: ok = False
    return {"status": "ok" if ok else "degraded", "database": ok, "ai_configured": settings.ai_configured, "razorpay": settings.razorpay_ready, "stripe": settings.stripe_ready,
            "libreoffice": bool(studio.SOFFICE), "app": settings.APP_NAME, "credit": settings.CREDIT_LINE}
