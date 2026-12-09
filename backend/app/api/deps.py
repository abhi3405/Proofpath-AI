import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from ..core.db import get_db
from ..core.security import decode_token
from ..models import User

bearer = HTTPBearer(auto_error=False)

def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not cred: raise HTTPException(401, "Not authenticated")
    try: uid = decode_token(cred.credentials, "access")
    except jwt.ExpiredSignatureError: raise HTTPException(401, "Session expired")
    except jwt.PyJWTError: raise HTTPException(401, "Invalid token")
    user = db.get(User, uid)
    if not user: raise HTTPException(401, "User not found")
    return user

def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin": raise HTTPException(403, "Administrator access required")
    return user

def owned(db: Session, model, obj_id: int, user: User):
    """Fetch an object only if it belongs to the user. 404 (not 403) to avoid leaking existence."""
    obj = db.get(model, obj_id)
    if not obj or obj.user_id != user.id: raise HTTPException(404, "Not found")
    return obj
