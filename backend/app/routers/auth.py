from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AdminUser, PasswordReset
from ..passwords import check_password_strength, consume_reset_token, create_reset_token, send_reset_email
from ..security import current_admin, hash_pw, make_token, verify_pw

router = APIRouter(prefix="/api/auth", tags=["auth"])


class ForgotIn(BaseModel):
    identifier: str


class ResetIn(BaseModel):
    token: str
    new_password: str


class ChangeIn(BaseModel):
    current_password: str
    new_password: str


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(AdminUser).where(AdminUser.username == form.username))
    if not user or not verify_pw(form.password, user.password_hash):
        raise HTTPException(401, "Nom d'utilisateur ou mot de passe incorrect")
    if not user.is_active:
        raise HTTPException(403, "Ce compte est désactivé. Contactez le super administrateur.")
    return {"access_token": make_token(user), "token_type": "bearer", "username": user.username, "role": user.role}


@router.get("/me")
def me(user=Depends(current_admin)):
    return {"username": user.username, "email": user.email, "role": user.role}


@router.post("/forgot-password")
def forgot_password(p: ForgotIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    ident = p.identifier.strip()
    user = db.scalar(select(AdminUser).where(or_(AdminUser.username == ident, func.lower(AdminUser.email) == ident.lower())))
    if user and user.is_active and user.email:
        recent = db.scalar(select(PasswordReset.id).where(
            PasswordReset.user_id == user.id, PasswordReset.created_at > datetime.now(timezone.utc) - timedelta(seconds=60)))
        if not recent:
            raw = create_reset_token(db, user)
            bg.add_task(send_reset_email, user.email, user.username, raw)
    return {"message": "Si un compte correspond, un email avec un lien de réinitialisation vient d'être envoyé."}


@router.post("/reset-password")
def reset_password(p: ResetIn, db: Session = Depends(get_db)):
    check_password_strength(p.new_password)
    user = consume_reset_token(db, p.token)
    user.password_hash = hash_pw(p.new_password)
    user.token_version = (user.token_version or 0) + 1
    db.commit()
    return {"message": "Mot de passe modifié. Vous pouvez vous connecter."}


@router.post("/change-password")
def change_password(p: ChangeIn, user=Depends(current_admin), db: Session = Depends(get_db)):
    if not verify_pw(p.current_password, user.password_hash):
        raise HTTPException(400, "Mot de passe actuel incorrect")
    check_password_strength(p.new_password)
    user.password_hash = hash_pw(p.new_password)
    user.token_version = (user.token_version or 0) + 1
    db.commit()
    return {"access_token": make_token(user)}
