from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import CoOccupant, Contact, Occupancy, Payment, Room, Tenant
from ..security import current_admin
from ..services import occ_out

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
    monthly_rent: int | None = Field(None, ge=0)
    deposit: int | None = Field(None, ge=0)
    notes: str | None = None


class CheckOut(BaseModel):
    end_date: date | None = None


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


@router.get("/rooms/{rid}")
def room_detail(rid: int, db: Session = Depends(get_db)):
    room = _get(db, Room, rid)
    cur = next((o for o in room.occupancies if o.end_date is None), None)
    return {
        "room": {"id": room.id, "code": room.code, "type": room.type, "monthly_rent": room.monthly_rent, "notes": room.notes,
                 "level_code": room.level.code, "building_id": room.level.building_id, "building_name": room.level.building.name},
        "current": occ_out(cur) if cur else None,
        "history": [occ_out(o) for o in room.occupancies if o is not cur],
    }


@router.post("/rooms/{rid}/occupancies", status_code=201)
def check_in(rid: int, p: CheckIn, db: Session = Depends(get_db)):
    room = _get(db, Room, rid)
    if any(o.end_date is None for o in room.occupancies):
        raise HTTPException(409, "Cette chambre a déjà un occupant actuel. Enregistrez d'abord son départ.")
    if p.tenant_id:
        tenant = _get(db, Tenant, p.tenant_id)
    elif p.tenant:
        t = p.tenant
        tenant = db.scalar(select(Tenant).where(Tenant.id_number == t.id_number.strip()))
        if tenant:
            tenant.phone = t.phone or tenant.phone
            tenant.contacts.clear()
        else:
            tenant = Tenant(full_name=t.full_name.strip(), id_number=t.id_number.strip(), id_type=t.id_type, nationality=t.nationality)
            tenant.phone = t.phone
            db.add(tenant)
        tenant.contacts.extend(Contact(**c.model_dump()) for c in t.contacts)
    else:
        raise HTTPException(422, "Renseignez le locataire (tenant ou tenant_id)")
    occ = Occupancy(room=room, tenant=tenant, start_date=p.start_date, monthly_rent=p.monthly_rent, deposit=p.deposit, notes=p.notes)
    occ.co_occupants = [CoOccupant(**c.model_dump()) for c in p.co_occupants]
    db.add(occ)
    db.commit()
    return {"id": occ.id, "tenant_id": tenant.id}


@router.patch("/occupancies/{oid}")
def patch_occ(oid: int, p: OccPatch, db: Session = Depends(get_db)):
    o = _get(db, Occupancy, oid)
    for k, v in p.model_dump(exclude_unset=True).items():
        setattr(o, k, v)
    db.commit()
    return {"ok": True}


@router.post("/occupancies/{oid}/checkout")
def check_out(oid: int, p: CheckOut, db: Session = Depends(get_db)):
    o = _get(db, Occupancy, oid)
    end = p.end_date or date.today()
    if end < o.start_date:
        raise HTTPException(422, "La date de départ précède la date d'entrée")
    o.end_date = end
    db.commit()
    return {"ok": True}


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
def add_payment(oid: int, p: PaymentIn, db: Session = Depends(get_db)):
    o = _get(db, Occupancy, oid)
    pay = Payment(amount=p.amount, paid_on=p.paid_on or date.today(), period=p.period, method=p.method, note=p.note)
    o.payments.append(pay)
    db.commit()
    return {"id": pay.id}


@router.delete("/payments/{pid}", status_code=204)
def del_payment(pid: int, db: Session = Depends(get_db)):
    db.delete(_get(db, Payment, pid))
    db.commit()
