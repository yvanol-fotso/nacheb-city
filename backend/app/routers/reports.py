import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import Level, Occupancy, Payment, Room
from ..security import current_admin

router = APIRouter(prefix="/api/reports", tags=["rapports"], dependencies=[Depends(current_admin)])


@router.get("/payments.csv")
def payments_csv(month: str | None = Query(None, pattern=r"^\d{4}-\d{2}$"), building_id: int | None = None, db: Session = Depends(get_db)):
    stmt = select(Payment).options(
        selectinload(Payment.occupancy).options(
            selectinload(Occupancy.tenant),
            selectinload(Occupancy.room).selectinload(Room.level).selectinload(Level.building),
        )
    ).order_by(Payment.paid_on, Payment.id)
    if month:
        y, m = int(month[:4]), int(month[5:])
        stmt = stmt.where(Payment.paid_on >= date(y, m, 1), Payment.paid_on < (date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)))
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Date", "Immeuble", "Logement", "Locataire", "Montant", "Mois concerné", "Moyen", "Note", "Enregistré par"])
    for p in db.scalars(stmt).all():
        o = p.occupancy
        b = o.room.level.building
        if building_id and b.id != building_id:
            continue
        w.writerow([p.paid_on.isoformat(), b.name, o.room.code, o.tenant.full_name, p.amount, p.period or "", p.method or "", p.note or "", p.recorded_by or ""])
    name = f"versements-{month or 'tous'}.csv"
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}"'})
