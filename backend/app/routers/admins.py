from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..audit import record
from ..db import get_db
from ..models import AdminUser
from ..passwords import check_password_strength, create_reset_token, send_reset_email
from ..security import current_super, hash_pw

router = APIRouter(prefix="/api/admins", tags=["administrateurs"], dependencies=[Depends(current_super)])
EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class AdminIn(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    email: str | None = Field(None, pattern=EMAIL)
    password: str


class AdminPatch(BaseModel):
    email: str | None = Field(None, pattern=EMAIL)
    is_active: bool | None = None


class PasswordIn(BaseModel):
    password: str


def _out(u: AdminUser) -> dict:
    return {"id": u.id, "username": u.username, "email": u.email, "role": u.role, "is_active": u.is_active}


def _target(db: Session, aid: int) -> AdminUser:
    u = db.get(AdminUser, aid)
    if not u:
        raise HTTPException(404, "Administrateur introuvable")
    return u


def _no_super(u: AdminUser):
    if u.role == "super_admin":
        raise HTTPException(400, "Le compte super administrateur se gère depuis « Mon compte » ou la configuration du serveur.")


def _email_free(db: Session, email: str | None, except_id: int | None = None):
    if email and db.scalar(select(AdminUser.id).where(func.lower(AdminUser.email) == email.lower(), AdminUser.id != (except_id or 0))):
        raise HTTPException(409, "Cet email est déjà utilisé")


@router.get("")
def list_admins(db: Session = Depends(get_db)):
    return [_out(u) for u in db.scalars(select(AdminUser).order_by(AdminUser.role.desc(), AdminUser.username))]


@router.post("", status_code=201)
def create_admin(p: AdminIn, db: Session = Depends(get_db), me: AdminUser = Depends(current_super)):
    check_password_strength(p.password)
    username = p.username.strip()
    if db.scalar(select(AdminUser.id).where(AdminUser.username == username)):
        raise HTTPException(409, "Ce nom d'utilisateur existe déjà")
    _email_free(db, p.email)
    u = AdminUser(username=username, email=p.email.lower() if p.email else None, password_hash=hash_pw(p.password), role="admin", is_active=True)
    db.add(u)
    record(db, me, "Administrateur créé", username)
    db.commit()
    return _out(u)


@router.patch("/{aid}")
def patch_admin(aid: int, p: AdminPatch, db: Session = Depends(get_db), me: AdminUser = Depends(current_super)):
    u = _target(db, aid)
    _no_super(u)
    if p.email is not None:
        _email_free(db, p.email, u.id)
        u.email = p.email.lower()
    if p.is_active is not None:
        u.is_active = p.is_active
        if not p.is_active:
            u.token_version = (u.token_version or 0) + 1
    record(db, me, "Administrateur modifié", f"{u.username}, {'actif' if u.is_active else 'désactivé'}")
    db.commit()
    return _out(u)


@router.post("/{aid}/reset-password")
def set_password(aid: int, p: PasswordIn, db: Session = Depends(get_db), me: AdminUser = Depends(current_super)):
    u = _target(db, aid)
    _no_super(u)
    check_password_strength(p.password)
    u.password_hash = hash_pw(p.password)
    u.token_version = (u.token_version or 0) + 1
    record(db, me, "Mot de passe imposé", u.username)
    db.commit()
    return {"ok": True}


@router.post("/{aid}/send-reset-link")
def send_link(aid: int, db: Session = Depends(get_db)):
    u = _target(db, aid)
    _no_super(u)
    if not u.email:
        raise HTTPException(422, "Cet administrateur n'a pas d'email")
    sent = send_reset_email(u.email, u.username, create_reset_token(db, u))
    return {"sent": sent}


@router.delete("/{aid}", status_code=204)
def delete_admin(aid: int, db: Session = Depends(get_db), me: AdminUser = Depends(current_super)):
    u = _target(db, aid)
    _no_super(u)
    record(db, me, "Administrateur supprimé", u.username)
    db.delete(u)
    db.commit()
