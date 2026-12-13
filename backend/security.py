"""Opaque revocable sessions; raw tokens are never stored in SQL."""
import hashlib
from datetime import datetime, timezone
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.auth_session import AuthSession
bearer = HTTPBearer(auto_error=False)

def request_limit_identity(authorization, fallback):
    """Resolve valid sessions to one account quota without trusting caller IDs."""
    from backend.db.database import SessionLocal
    if not authorization or not authorization.lower().startswith('bearer '):
        return 'anonymous:'+fallback
    try:
        with SessionLocal() as db:
            session=db.get(AuthSession,token_hash(authorization[7:].strip()))
            if session:
                expires=session.expires_at
                expires=expires.replace(tzinfo=timezone.utc) if expires.tzinfo is None else expires.astimezone(timezone.utc)
                if expires>datetime.now(timezone.utc):return 'account:'+str(session.user_id)
    except Exception:
        pass
    return 'anonymous:'+fallback
def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()
def current_user_id(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)) -> int:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Sign in to use saved records", headers={"WWW-Authenticate": "Bearer"})
    session = db.query(AuthSession).filter_by(token_hash=token_hash(credentials.credentials)).first()
    expires = None if session is None else session.expires_at
    if expires is not None:
        expires = expires.replace(tzinfo=timezone.utc) if expires.tzinfo is None else expires.astimezone(timezone.utc)
    if expires is None or expires <= datetime.now(timezone.utc):
        raise HTTPException(401, "Session expired or revoked", headers={"WWW-Authenticate": "Bearer"})
    return session.user_id
async def owned_db(request: Request, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    selectors = [request.path_params.get("user_id"), request.query_params.get("user_id")]
    if request.method in {"POST", "PUT", "PATCH"} and "application/json" in request.headers.get("content-type", ""):
        body = await request.json()
        if isinstance(body, dict):
            selectors.append(body.get("user_id"))
    for selector in selectors:
        if selector is not None and str(selector) != str(user_id):
            raise HTTPException(403, "You can only access your own records")
    db.info["user_id"] = user_id
    return db
