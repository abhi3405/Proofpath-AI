"""Credit wallet, audit, usage. Studio code must never import `charge`."""
import json
from sqlalchemy import update, select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .models import Wallet, CreditTx, AuditLog, AiUsage, Setting
from .core.security import utcnow

class InsufficientCredits(Exception):
    def __init__(self, needed: int, have: int):
        self.needed, self.have = needed, have
        super().__init__(f"Not enough AI credits (need {needed}, have {have}).")

def audit(db: Session, user_id, action: str, detail: str = ""):
    db.add(AuditLog(user_id=user_id, action=action, detail=detail[:400]))

def balance(db: Session, uid: int) -> int:
    w = db.get(Wallet, uid)
    return w.balance if w else 0

def ensure_wallet(db: Session, uid: int):
    if not db.get(Wallet, uid): db.add(Wallet(user_id=uid, balance=0)); db.flush()

def _apply(db: Session, uid: int, delta: int, kind: str, reason: str, idem: str) -> bool:
    """Atomically change balance and append a ledger row. Returns False if idem key was already applied."""
    try:
        with db.begin_nested():  # savepoint: a duplicate key rolls back the balance change too
            if delta < 0:
                res = db.execute(update(Wallet).where(Wallet.user_id == uid, Wallet.balance >= -delta).values(balance=Wallet.balance + delta))
                if res.rowcount != 1:
                    raise InsufficientCredits(-delta, balance(db, uid))
            else:
                res = db.execute(update(Wallet).where(Wallet.user_id == uid).values(balance=Wallet.balance + delta))
                if res.rowcount != 1: raise ValueError("wallet missing")
            bal = db.execute(select(Wallet.balance).where(Wallet.user_id == uid)).scalar_one()
            db.add(CreditTx(user_id=uid, amount=delta, balance_after=bal, kind=kind, reason=reason[:200], idem_key=idem))
            db.flush()
        return True
    except IntegrityError:
        return False

def grant(db, uid, amount, kind, reason, idem) -> bool:
    ensure_wallet(db, uid)
    return _apply(db, uid, abs(amount), kind, reason, idem)

def check_can_afford(db, uid, amount):
    b = balance(db, uid)
    if b < amount: raise InsufficientCredits(amount, b)

def charge(db, uid, amount, feature, idem, tokens_in=0, tokens_out=0) -> bool:
    """Call ONLY after the AI work succeeded. Duplicate idem keys are ignored (no double charge)."""
    ok = _apply(db, uid, -abs(amount), "usage", feature, f"usage:{idem}")
    if ok: db.add(AiUsage(user_id=uid, feature=feature, tokens_in=tokens_in, tokens_out=tokens_out, credits=amount))
    return ok

def get_setting(db, key, default=""):
    s = db.get(Setting, key); return s.value if s else default

def set_setting(db, key, value):
    s = db.get(Setting, key)
    if s: s.value = value
    else: db.add(Setting(key=key, value=value))
