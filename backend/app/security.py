from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import AdminUser

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_pw(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_pw(p: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(p.encode(), h.encode())
    except ValueError:
        return False


def make_token(user: AdminUser) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": user.username, "v": user.token_version or 0, "exp": exp}, settings.secret_key, algorithm="HS256")


def current_admin(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> AdminUser:
    err = HTTPException(401, "Session expirée, reconnectez-vous", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise err
    user = db.scalar(select(AdminUser).where(AdminUser.username == payload.get("sub")))
    if not user or not user.is_active or payload.get("v", 0) != (user.token_version or 0):
        raise err
    return user


def current_super(user: AdminUser = Depends(current_admin)) -> AdminUser:
    if user.role != "super_admin":
        raise HTTPException(403, "Réservé au super administrateur")
    return user
