from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..audit import amount, record
from ..models import AdminUser, CoOccupant, Contact, Occupancy, Payment, RentChange, Room, Tenant
from ..security import current_admin
from ..services import due_until, money, occ_out, rent_at

router = APIRouter(prefix="/api", tags=["occupations"], dependencies=[Depends(current_admin)])


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    phone: str = Field(min_length=3, max_length=40)
    relation: str | None = None


class CoOccIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    id_number: str | None = None
    phone: str | None = None
    relation: str | None = None


class TenantIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    id_number: str = Field(min_length=2, max_length=80)
    id_type: str = "CNI"
    nationality: str | None = None
    phone: str | None = None
    whatsapp: str | None = None
    contacts: list[ContactIn] = Field(min_length=1)


class CheckIn(BaseModel):
    tenant_id: int | None = None
    tenant: TenantIn | None = None
    start_date: date
    monthly_rent: int = Field(ge=0)
    deposit: int = Field(0, ge=0)
    notes: str | None = None
    co_occupants: list[CoOccIn] = []


class OccPatch(BaseModel):
    start_date: date | None = None
    monthly_rent: int | None = Field(None, ge=0)
    deposit: int | None = Field(None, ge=0)
    notes: str | None = None


class CheckOut(BaseModel):
    end_date: date | None = None
    keys_returned: bool = False
    exit_note: str | None = None
    deposit_refunded: int = Field(0, ge=0)


class RentChangeIn(BaseModel):
    amount: int = Field(gt=0)
    effective_month: str = Field(pattern=r"^\d{4}-\d{2}$")


class PaymentIn(BaseModel):
    amount: int = Field(gt=0)
    paid_on: date | None = None
    period: str | None = Field(None, pattern=r"^\d{4}-\d{2}$")
    method: str | None = None
    note: str | None = None


def _get(db, model, id):
    obj = db.get(model, id)
    if not obj:
        raise HTTPException(404, "Introuvable")
    return obj


def _no_overlap(room: Room, start: date, end: date | None, exclude_id: int | None = None):
    for o in room.occupancies:
        if o.id == exclude_id:
            continue
        if o.start_date < (end or date.max) and (o.end_date or date.max) > start:
            until = f"sortie le {o.end_date.strftime('%d/%m/%Y')}" if o.end_date else "toujours en cours"
            raise HTTPException(409, f"Ces dates chevauchent le séjour de {o.tenant.full_name} ({until}).")


@router.get("/rooms/{rid}")
def room_detail(rid: int, db: Session = Depends(get_db)):
    room = _get(db, Room, rid)
    cur = next((o for o in room.occupancies if o.end_date is None), None)
    return {
        "room": {"id": room.id, "code": room.code, "type": room.type, "monthly_rent": room.monthly_rent, "notes": room.notes,
                 "level_code": room.level.code, "building_id": room.level.building_id, "building_name": room.level.building.name,
                 "address": room.level.building.address, "deposit_enabled": room.level.building.deposit_enabled,
                 "owner": {"name": room.level.building.owner_name, "id_number": room.level.building.owner_id, "phone": room.level.building.owner_phone},
                 "can_delete": not room.occupancies},
        "current": occ_out(cur) if cur else None,
        "history": [occ_out(o) for o in room.occupancies if o is not cur],
    }


@router.post("/rooms/{rid}/occupancies", status_code=201)
def check_in(rid: int, p: CheckIn, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    room = _get(db, Room, rid)
    if any(o.end_date is None for o in room.occupancies):
        raise HTTPException(409, "Ce logement a déjà un occupant actuel. Enregistrez d'abord son départ.")
    _no_overlap(room, p.start_date, None)
    if p.tenant_id:
        tenant = _get(db, Tenant, p.tenant_id)
    elif p.tenant:
        t = p.tenant
        tenant = db.scalar(select(Tenant).where(Tenant.id_number == t.id_number.strip()))
        if tenant:
            tenant.phone = t.phone or tenant.phone
            tenant.whatsapp = t.whatsapp or tenant.whatsapp
            tenant.contacts.clear()
        else:
            tenant = Tenant(full_name=t.full_name.strip(), id_number=t.id_number.strip(), id_type=t.id_type, nationality=t.nationality)
            tenant.phone = t.phone
            tenant.whatsapp = t.whatsapp
            db.add(tenant)
        tenant.contacts.extend(Contact(**c.model_dump()) for c in t.contacts)
    else:
        raise HTTPException(422, "Renseignez le locataire (tenant ou tenant_id)")
    deposit = p.deposit if room.level.building.deposit_enabled else 0
    occ = Occupancy(room=room, tenant=tenant, start_date=p.start_date, monthly_rent=p.monthly_rent, deposit=deposit, notes=p.notes)
    occ.co_occupants = [CoOccupant(**c.model_dump()) for c in p.co_occupants]
    db.add(occ)
    record(db, user, "Entrée", f"{tenant.full_name}, {room.level.building.name} {room.code}, loyer {amount(p.monthly_rent)}")
    db.commit()
    return {"id": occ.id, "tenant_id": tenant.id}


@router.patch("/occupancies/{oid}")
def patch_occ(oid: int, p: OccPatch, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    o = _get(db, Occupancy, oid)
    data = p.model_dump(exclude_unset=True)
    if not o.room.level.building.deposit_enabled:
        data.pop("deposit", None)
    if data.get("start_date"):
        if o.end_date and data["start_date"] > o.end_date:
            raise HTTPException(422, "La date d'entrée est après la date de sortie")
        _no_overlap(o.room, data["start_date"], o.end_date, o.id)
    for k, v in data.items():
        if v is not None or k == "notes":
            setattr(o, k, v)
    record(db, user, "Séjour modifié", f"{o.tenant.full_name}, {o.room.code}")
    db.commit()
    return {"ok": True}


@router.get("/occupancies/{oid}/settlement")
def settlement(oid: int, end_date: date | None = None, db: Session = Depends(get_db)):
    o = _get(db, Occupancy, oid)
    end = end_date or date.today()
    months, due = due_until(o, end, end)
    paid = sum(p.amount for p in o.payments)
    return {"end_date": end.isoformat(), "months": months, "due": due, "paid": paid, "balance": due - paid, "deposit": o.deposit}


@router.post("/occupancies/{oid}/checkout")
def check_out(oid: int, p: CheckOut, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    o = _get(db, Occupancy, oid)
    if o.end_date is not None:
        raise HTTPException(409, "Cet occupant est déjà parti")
    end = p.end_date or date.today()
    if end < o.start_date:
        raise HTTPException(422, "La date de départ précède la date d'entrée")
    o.end_date = end
    o.keys_returned = p.keys_returned
    o.exit_note = p.exit_note
    o.deposit_refunded = min(p.deposit_refunded, o.deposit)
    record(db, user, "Départ", f"{o.tenant.full_name}, {o.room.level.building.name} {o.room.code}, le {end.strftime('%d/%m/%Y')}")
    db.commit()
    return {"ok": True}


@router.post("/occupancies/{oid}/reopen")
def reopen(oid: int, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    o = _get(db, Occupancy, oid)
    if o.end_date is None:
        raise HTTPException(409, "Cet occupant n'est pas parti")
    _no_overlap(o.room, o.start_date, None, o.id)
    o.end_date = None
    o.keys_returned = False
    o.exit_note = None
    o.deposit_refunded = 0
    record(db, user, "Départ annulé", f"{o.tenant.full_name}, {o.room.code}")
    db.commit()
    return {"ok": True}


@router.get("/occupancies/{oid}")
def occupancy_detail(oid: int, db: Session = Depends(get_db)):
    o = _get(db, Occupancy, oid)
    b = o.room.level.building
    return {**occ_out(o), "address": b.address, "room_type": o.room.type, "deposit_enabled": b.deposit_enabled,
            "owner": {"name": b.owner_name, "id_number": b.owner_id, "phone": b.owner_phone}}


@router.post("/occupancies/{oid}/rent-changes", status_code=201)
def add_rent_change(oid: int, p: RentChangeIn, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    o = _get(db, Occupancy, oid)
    y, m = int(p.effective_month[:4]), int(p.effective_month[5:])
    if not 1 <= m <= 12:
        raise HTTPException(422, "Mois invalide")
    eff = date(y, m, 1)
    if eff < o.start_date.replace(day=1):
        raise HTTPException(422, "Le nouveau loyer ne peut pas commencer avant l'entrée du locataire")
    if o.end_date:
        raise HTTPException(409, "Cet occupant est déjà parti")
    same = next((c for c in o.rent_changes if c.effective_month == eff), None)
    if same:
        same.amount = p.amount
    else:
        o.rent_changes.append(RentChange(effective_month=eff, amount=p.amount, created_by=user.username))
    record(db, user, "Loyer modifié", f"{o.tenant.full_name}, {o.room.code}: {amount(p.amount)} à partir de {p.effective_month}")
    db.commit()
    return {"ok": True}


@router.delete("/rent-changes/{cid}", status_code=204)
def del_rent_change(cid: int, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    c = _get(db, RentChange, cid)
    record(db, user, "Changement de loyer supprimé", f"{c.occupancy.tenant.full_name}, {c.occupancy.room.code}")
    db.delete(c)
    db.commit()


@router.post("/occupancies/{oid}/co-occupants", status_code=201)
def add_co(oid: int, p: CoOccIn, db: Session = Depends(get_db)):
    o = _get(db, Occupancy, oid)
    c = CoOccupant(**p.model_dump())
    o.co_occupants.append(c)
    db.commit()
    return {"id": c.id}


@router.delete("/co-occupants/{cid}", status_code=204)
def del_co(cid: int, db: Session = Depends(get_db)):
    db.delete(_get(db, CoOccupant, cid))
    db.commit()


@router.post("/occupancies/{oid}/payments", status_code=201)
def add_payment(oid: int, p: PaymentIn, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    o = _get(db, Occupancy, oid)
    pay = Payment(amount=p.amount, paid_on=p.paid_on or date.today(), period=p.period, method=p.method, note=p.note, recorded_by=user.username)
    o.payments.append(pay)
    record(db, user, "Versement", f"{amount(p.amount)}, {o.tenant.full_name}, {o.room.level.building.name} {o.room.code}")
    db.commit()
    return {"id": pay.id}


@router.get("/payments/{pid}/receipt")
def receipt(pid: int, db: Session = Depends(get_db)):
    pay = _get(db, Payment, pid)
    o = pay.occupancy
    b = o.room.level.building
    return {
        "id": pay.id, "amount": pay.amount, "paid_on": pay.paid_on.isoformat(), "period": pay.period, "method": pay.method,
        "note": pay.note, "recorded_by": pay.recorded_by, "tenant_name": o.tenant.full_name, "id_number": o.tenant.id_number,
        "room_code": o.room.code, "room_type": o.room.type, "building_name": b.name, "address": b.address,
        "monthly_rent": rent_at(o, int(pay.period[:4]), int(pay.period[5:])) if pay.period else o.monthly_rent, "balance": money(o)[3],
    }


@router.delete("/payments/{pid}", status_code=204)
def del_payment(pid: int, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    pay = _get(db, Payment, pid)
    o = pay.occupancy
    record(db, user, "Versement supprimé", f"{amount(pay.amount)}, {o.tenant.full_name}, {o.room.code}")
    db.delete(pay)
    db.commit()
