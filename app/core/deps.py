from datetime import datetime, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.security import decode_token
from app.models.entities import User, Role

bearer=HTTPBearer(auto_error=False)

def current_user(credentials: HTTPAuthorizationCredentials=Depends(bearer), db: Session=Depends(get_db)) -> User:
    if not credentials: raise HTTPException(status_code=401, detail='Authentication required')
    try:
        payload=decode_token(credentials.credentials)
        if payload.get('type')!='access': raise ValueError()
    except Exception:
        raise HTTPException(status_code=401, detail='Invalid or expired token')
    user=db.get(User,payload['sub'])
    if not user or not user.is_active: raise HTTPException(status_code=401, detail='Inactive account')
    if user.locked_until and user.locked_until > datetime.now(timezone.utc): raise HTTPException(status_code=423, detail='Account locked')
    return user

def require_roles(*roles: Role):
    def dep(user: User=Depends(current_user)):
        if user.role not in roles: raise HTTPException(status_code=403, detail='Insufficient permission')
        return user
    return dep
