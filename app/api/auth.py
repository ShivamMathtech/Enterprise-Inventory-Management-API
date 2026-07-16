from datetime import datetime, timezone, timedelta
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.common import *
from app.models.entities import User, RefreshToken, Role
from app.core.security import *
from app.core.deps import current_user, require_roles
from app.services import audit

router=APIRouter(prefix='/auth',tags=['Authentication'])

@router.post('/login',response_model=TokenOut)
def login(data:LoginIn,db:Session=Depends(get_db)):
    user=db.scalar(select(User).where(User.email==data.email.lower()))
    now=datetime.now(timezone.utc)
    if not user or not verify_password(data.password,user.password_hash):
        if user:
            user.failed_login_attempts+=1
            if user.failed_login_attempts>=5: user.locked_until=now+timedelta(minutes=15)
            db.commit()
        raise HTTPException(401,'Invalid credentials')
    if not user.is_active: raise HTTPException(403,'Account disabled')
    user.failed_login_attempts=0; user.locked_until=None
    access=create_access_token(user.id,user.role.value)
    refresh,payload=create_refresh_token(user.id)
    db.add(RefreshToken(user_id=user.id,token_hash=token_hash(refresh),family_id=payload['family'],expires_at=payload['exp'] if isinstance(payload['exp'], datetime) else datetime.fromtimestamp(payload['exp'], timezone.utc)))
    audit(db,user.id,'login','user',user.id); db.commit()
    return TokenOut(access_token=access,refresh_token=refresh)

@router.post('/refresh',response_model=TokenOut)
def refresh(data:RefreshIn,db:Session=Depends(get_db)):
    try:
        payload=decode_token(data.refresh_token)
        if payload.get('type')!='refresh': raise ValueError()
    except Exception: raise HTTPException(401,'Invalid refresh token')
    h=token_hash(data.refresh_token); row=db.scalar(select(RefreshToken).where(RefreshToken.token_hash==h))
    if not row or row.revoked_at:
        family=payload.get('family')
        if family:
            db.execute(update(RefreshToken).where(RefreshToken.family_id==family,RefreshToken.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
            db.commit()
        raise HTTPException(401,'Refresh token reuse detected')
    user=db.get(User,row.user_id)
    new_refresh,new_payload=create_refresh_token(user.id,row.family_id)
    row.revoked_at=datetime.now(timezone.utc); row.replaced_by_hash=token_hash(new_refresh)
    db.add(RefreshToken(user_id=user.id,token_hash=token_hash(new_refresh),family_id=row.family_id,expires_at=new_payload['exp'] if isinstance(new_payload['exp'], datetime) else datetime.fromtimestamp(new_payload['exp'], timezone.utc)))
    db.commit(); return TokenOut(access_token=create_access_token(user.id,user.role.value),refresh_token=new_refresh)

@router.post('/logout',response_model=Message)
def logout(data:RefreshIn,db:Session=Depends(get_db)):
    row=db.scalar(select(RefreshToken).where(RefreshToken.token_hash==token_hash(data.refresh_token)))
    if row and not row.revoked_at: row.revoked_at=datetime.now(timezone.utc); db.commit()
    return Message(message='Logged out')

@router.get('/me',response_model=UserOut)
def me(user:User=Depends(current_user)): return user

@router.post('/users',response_model=UserOut,status_code=201)
def create_user(data:UserCreate,db:Session=Depends(get_db),admin:User=Depends(require_roles(Role.super_admin))):
    if db.scalar(select(User).where(User.email==data.email.lower())): raise HTTPException(409,'Email already exists')
    try: role=Role(data.role)
    except ValueError: raise HTTPException(422,'Invalid role')
    user=User(email=data.email.lower(),full_name=data.full_name,password_hash=hash_password(data.password),role=role)
    db.add(user); db.flush(); audit(db,admin.id,'create_user','user',user.id,{'role':role.value}); db.commit(); db.refresh(user); return user

@router.get('/users',response_model=list[UserOut])
def list_users(db:Session=Depends(get_db),admin:User=Depends(require_roles(Role.super_admin,Role.auditor))):
    return db.scalars(select(User).order_by(User.created_at.desc())).all()
