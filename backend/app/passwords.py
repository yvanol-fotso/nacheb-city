import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from .config import settings
from .mailer import send_mail
from .models import AdminUser, PasswordReset


def check_password_strength(pw: str) -> None:
    if len(pw) < 8:
        raise HTTPException(422, "Le mot de passe doit contenir au moins 8 caractères")


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def create_reset_token(db: Session, user: AdminUser) -> str:
    now = datetime.now(timezone.utc)
    db.execute(update(PasswordReset).where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None)).values(used_at=now))
    raw = secrets.token_urlsafe(32)
    db.add(PasswordReset(user_id=user.id, token_hash=_hash(raw), expires_at=now + timedelta(minutes=settings.reset_minutes)))
    db.commit()
    return raw


def send_reset_email(email: str, username: str, raw_token: str) -> bool:
    link = f"{settings.frontend_url}/reset-password?token={raw_token}"
    body = (f"Bonjour {username},\n\nPour choisir un nouveau mot de passe {settings.app_name}, ouvrez ce lien "
            f"(valable {settings.reset_minutes} minutes, utilisable une seule fois) :\n\n{link}\n\n"
            "Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.")
    return send_mail(email, f"{settings.app_name} — nouveau mot de passe", body)


def consume_reset_token(db: Session, raw: str) -> AdminUser:
    pr = db.query(PasswordReset).filter(PasswordReset.token_hash == _hash(raw)).first()
    bad = HTTPException(400, "Lien invalide ou expiré. Demandez-en un nouveau.")
    if not pr or pr.used_at is not None:
        raise bad
    exp = pr.expires_at if pr.expires_at.tzinfo else pr.expires_at.replace(tzinfo=timezone.utc)
    user = db.get(AdminUser, pr.user_id)
    if exp < datetime.now(timezone.utc) or not user or not user.is_active:
        raise bad
    pr.used_at = datetime.now(timezone.utc)
    return user
