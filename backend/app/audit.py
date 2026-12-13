from .models import AdminUser, AuditLog


def amount(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " FCFA"


def record(db, user: AdminUser, action: str, detail: str = "") -> None:
    db.add(AuditLog(username=user.username, action=action, detail=detail))
