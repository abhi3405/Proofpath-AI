import base64, hashlib, secrets, datetime as dt
import bcrypt, jwt
from .config import settings

def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)

def _pre(pw: str) -> bytes:  # SHA-256 prehash avoids bcrypt's 72-byte truncation
    return base64.b64encode(hashlib.sha256(pw.encode()).digest())

def hash_password(pw: str) -> str:
    return bcrypt.hashpw(_pre(pw), bcrypt.gensalt()).decode()

def verify_password(pw: str, hashed: str) -> bool:
    try: return bcrypt.checkpw(_pre(pw), hashed.encode())
    except Exception: return False

def make_token(sub: int, purpose: str, minutes: int) -> str:
    now = utcnow()
    return jwt.encode({"sub": str(sub), "purpose": purpose, "iat": now, "exp": now + dt.timedelta(minutes=minutes)},
                      settings.JWT_SECRET_KEY, algorithm="HS256")

def decode_token(token: str, purpose: str) -> int:
    data = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
    if data.get("purpose") != purpose: raise jwt.InvalidTokenError("wrong purpose")
    return int(data["sub"])

def new_refresh_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(48)
    return raw, hashlib.sha256(raw.encode()).hexdigest()

def hash_refresh(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
