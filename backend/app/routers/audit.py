from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AuditLog
from ..security import current_super

router = APIRouter(prefix="/api/audit", tags=["journal"], dependencies=[Depends(current_super)])


@router.get("")
def journal(limit: int = Query(200, ge=1, le=1000), q: str = "", db: Session = Depends(get_db)):
    stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
    rows = db.scalars(stmt).all()
    needle = q.strip().lower()
    return [
        {"id": r.id, "at": r.at.isoformat(), "username": r.username, "action": r.action, "detail": r.detail or ""}
        for r in rows
        if not needle or needle in f"{r.username} {r.action} {r.detail or ''}".lower()
    ]
