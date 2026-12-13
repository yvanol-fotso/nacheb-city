from datetime import date, datetime
from math import ceil

from .models import Occupancy, Room, Tenant


def _months(start: date, stop: date):
    y, m = start.year, start.month
    while (y, m) <= (stop.year, stop.month):
        yield y, m
        m += 1
        if m > 12:
            y, m = y + 1, 1


def rent_at(o: Occupancy, y: int, m: int) -> int:
    amount = o.monthly_rent
    for c in sorted(o.rent_changes, key=lambda c: c.effective_month):
        if (c.effective_month.year, c.effective_month.month) <= (y, m):
            amount = c.amount
    return amount


def due_until(o: Occupancy, end: date | None, today: date) -> tuple[int, int]:
    stop = min(end or today, today)
    if stop < o.start_date:
        return 0, 0
    months = list(_months(o.start_date, stop))
    return len(months), sum(rent_at(o, y, m) for y, m in months)


def current_rent(o: Occupancy, today: date | None = None) -> int:
    today = today or date.today()
    stop = max(min(o.end_date or today, today), o.start_date)
    return rent_at(o, stop.year, stop.month)


def money(o: Occupancy, today: date | None = None):
    today = today or date.today()
    months, due = due_until(o, o.end_date, today)
    paid = sum(p.amount for p in o.payments)
    return months, due, paid, due - paid


def tenant_out(t: Tenant) -> dict:
    return {
        "id": t.id, "full_name": t.full_name, "id_number": t.id_number, "id_type": t.id_type,
        "nationality": t.nationality, "phone": t.phone, "whatsapp": t.whatsapp,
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
        "building_name": o.room.level.building.name, "building_id": o.room.level.building_id,
        "tenant": tenant_out(o.tenant),
        "start_date": o.start_date.isoformat(), "end_date": o.end_date.isoformat() if o.end_date else None,
        "monthly_rent": current_rent(o), "initial_rent": o.monthly_rent, "deposit": o.deposit, "notes": o.notes,
        "rent_changes": [{"id": c.id, "effective_month": c.effective_month.strftime("%Y-%m"), "amount": c.amount} for c in o.rent_changes],
        "exit_note": o.exit_note, "keys_returned": bool(o.keys_returned), "deposit_refunded": o.deposit_refunded or 0,
        "co_occupants": [
            {"id": c.id, "full_name": c.full_name, "id_number": c.id_number, "phone": c.phone, "relation": c.relation}
            for c in o.co_occupants
        ],
        "payments": [
            {"id": p.id, "amount": p.amount, "paid_on": p.paid_on.isoformat(), "period": p.period,
             "method": p.method, "note": p.note, "recorded_by": p.recorded_by}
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
    rent = current_rent(o)
    return ceil(bal / rent) if bal > 0 and rent else 0
