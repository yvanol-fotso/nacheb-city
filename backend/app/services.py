from datetime import date, datetime
from math import ceil

from .models import Occupancy, Room, Tenant


def months_due(start: date, end: date | None, today: date) -> int:
    stop = min(end or today, today)
    if stop < start:
        return 0
    return (stop.year - start.year) * 12 + stop.month - start.month + 1


def money(o: Occupancy, today: date | None = None):
    today = today or date.today()
    months = months_due(o.start_date, o.end_date, today)
    due = months * o.monthly_rent
    paid = sum(p.amount for p in o.payments)
    return months, due, paid, due - paid


def tenant_out(t: Tenant) -> dict:
    return {
        "id": t.id, "full_name": t.full_name, "id_number": t.id_number, "id_type": t.id_type,
        "nationality": t.nationality, "phone": t.phone,
        "contacts": [{"id": c.id, "name": c.name, "phone": c.phone, "relation": c.relation} for c in t.contacts],
        "documents": [
            {"id": d.id, "side": d.side, "filename": d.filename, "content_type": d.content_type,
             "uploaded_at": d.uploaded_at.isoformat() if isinstance(d.uploaded_at, datetime) else None}
            for d in t.documents
        ],
    }


def occ_out(o: Occupancy) -> dict:
    months, due, paid, balance = money(o)
    return {
        "id": o.id, "room_id": o.room_id, "room_code": o.room.code,
        "building_name": o.room.level.building.name,
        "tenant": tenant_out(o.tenant),
        "start_date": o.start_date.isoformat(), "end_date": o.end_date.isoformat() if o.end_date else None,
        "monthly_rent": o.monthly_rent, "deposit": o.deposit, "notes": o.notes,
        "co_occupants": [
            {"id": c.id, "full_name": c.full_name, "id_number": c.id_number, "phone": c.phone, "relation": c.relation}
            for c in o.co_occupants
        ],
        "payments": [
            {"id": p.id, "amount": p.amount, "paid_on": p.paid_on.isoformat(), "period": p.period,
             "method": p.method, "note": p.note}
            for p in o.payments
        ],
        "months": months, "due": due, "paid": paid, "balance": balance,
    }


def room_status(o: Occupancy | None) -> str:
    if not o:
        return "libre"
    return "retard" if money(o)[3] > 0 else "occupee"


def months_unpaid(o: Occupancy) -> int:
    bal = money(o)[3]
    return ceil(bal / o.monthly_rent) if bal > 0 and o.monthly_rent else 0
