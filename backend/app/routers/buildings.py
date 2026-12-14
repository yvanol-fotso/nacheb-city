from typing import Literal

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..audit import record
from ..models import AdminUser, Building, Level, Occupancy, Payment, Room
from ..security import current_admin
from ..services import current_rent, money, months_unpaid, rent_at, room_status

router = APIRouter(prefix="/api", tags=["immeubles"], dependencies=[Depends(current_admin)])
RoomType = Literal["chambre", "appartement", "studio"]
TYPE_ORDER = ("chambre", "studio", "appartement")


class Counts(BaseModel):
    chambres: int = Field(0, ge=0, le=100)
    studios: int = Field(0, ge=0, le=100)
    appartements: int = Field(0, ge=0, le=100)

    def counts(self) -> dict:
        return {"chambre": self.chambres, "studio": self.studios, "appartement": self.appartements}


class Rents(BaseModel):
    rent_chambre: int | None = Field(None, ge=0)
    rent_studio: int | None = Field(None, ge=0)
    rent_appartement: int | None = Field(None, ge=0)

    def rents(self) -> dict:
        return {"chambre": self.rent_chambre, "studio": self.rent_studio, "appartement": self.rent_appartement}


class Group(Counts):
    prefix: str = Field(min_length=1, max_length=10)
    count: int = Field(1, ge=1, le=50)
    start: int = Field(0, ge=0)


class BuildingIn(Rents):
    name: str = Field(min_length=1, max_length=150)
    address: str | None = None
    deposit_enabled: bool = False
    groups: list[Group] = []


class Fill(Counts, Rents):
    pass


class LevelIn(Fill):
    code: str = Field(min_length=1, max_length=20)


class LevelPatch(BaseModel):
    code: str = Field(min_length=1, max_length=20)


class BuildingPatch(BaseModel):
    name: str | None = None
    address: str | None = None
    owner_name: str | None = None
    owner_id: str | None = None
    owner_phone: str | None = None
    deposit_enabled: bool | None = None


class RoomIn(BaseModel):
    code: str | None = None
    type: RoomType = "chambre"
    monthly_rent: int | None = Field(None, ge=0)


class RoomPatch(BaseModel):
    code: str | None = None
    type: RoomType | None = None
    monthly_rent: int | None = Field(None, ge=0)
    notes: str | None = None


def _404():
    raise HTTPException(404, "Introuvable")


def _next_number(level: Level) -> int:
    nums = []
    for r in level.rooms:
        suffix = r.code[len(level.code):]
        if r.code.startswith(level.code) and suffix.isdigit():
            nums.append(int(suffix))
    return max(nums) + 1 if nums else 1


def _default_rents(db: Session, building_id: int) -> dict:
    out = {}
    for t in TYPE_ORDER:
        out[t] = db.scalar(
            select(Room.monthly_rent).join(Level).where(Level.building_id == building_id, Room.type == t, Room.monthly_rent > 0)
            .order_by(Room.id.desc()).limit(1)
        ) or 0
    return out


def _resolve(given: dict, default: dict) -> dict:
    return {t: (given[t] if given.get(t) is not None else default.get(t, 0)) for t in TYPE_ORDER}


def _fill(level: Level, counts: dict, rents: dict) -> int:
    n = _next_number(level)
    added = 0
    for t in TYPE_ORDER:
        for _ in range(counts.get(t, 0)):
            level.rooms.append(Room(code=f"{level.code}{n:02d}", type=t, monthly_rent=rents.get(t) or 0))
            n += 1
            added += 1
    return added


def _new_stats() -> dict:
    return {t: {"total": 0, "occupied": 0} for t in TYPE_ORDER}


def _kind(stats: dict) -> str:
    present = [t for t in TYPE_ORDER if stats[t]["total"]]
    return "vide" if not present else present[0] if len(present) == 1 else "mixte"


def _active(db: Session, room_ids: list[int]) -> dict[int, Occupancy]:
    if not room_ids:
        return {}
    rows = db.scalars(
        select(Occupancy).where(Occupancy.room_id.in_(room_ids), Occupancy.end_date.is_(None))
        .options(selectinload(Occupancy.tenant), selectinload(Occupancy.payments), selectinload(Occupancy.rent_changes), selectinload(Occupancy.co_occupants))
    ).all()
    return {o.room_id: o for o in rows}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    buildings = db.scalars(select(Building).order_by(Building.id)).all()
    rooms = db.execute(select(Room.id, Room.type, Level.building_id).join(Level, Room.level_id == Level.id)).all()
    active = db.scalars(
        select(Occupancy).where(Occupancy.end_date.is_(None)).options(
            selectinload(Occupancy.tenant), selectinload(Occupancy.payments), selectinload(Occupancy.rent_changes),
            selectinload(Occupancy.room).selectinload(Room.level).selectinload(Level.building))
    ).all()
    occupied_ids = {o.room_id for o in active}
    per_b: dict[int, dict] = {}
    total = _new_stats()
    for rid, rtype, bid in rooms:
        s = per_b.setdefault(bid, {"stats": _new_stats(), "occupied": 0, "late": 0, "rooms": 0})
        s["rooms"] += 1
        s["stats"][rtype]["total"] += 1
        total[rtype]["total"] += 1
        if rid in occupied_ids:
            s["occupied"] += 1
            s["stats"][rtype]["occupied"] += 1
            total[rtype]["occupied"] += 1
    first_day = date.today().replace(day=1)
    collected_by_b = dict(db.execute(
        select(Level.building_id, func.coalesce(func.sum(Payment.amount), 0)).select_from(Level)
        .join(Room, Room.level_id == Level.id).join(Occupancy, Occupancy.room_id == Room.id).join(Payment, Payment.occupancy_id == Occupancy.id)
        .where(Payment.paid_on >= first_day).group_by(Level.building_id)
    ).all())
    balance_by_b: dict[int, int] = {}
    late = []
    for o in active:
        bal = money(o)[3]
        if bal > 0:
            b = o.room.level.building
            per_b.setdefault(b.id, {"stats": _new_stats(), "occupied": 0, "late": 0, "rooms": 0})["late"] += 1
            balance_by_b[b.id] = balance_by_b.get(b.id, 0) + bal
            late.append({
                "occupancy_id": o.id, "room_id": o.room_id, "room_code": o.room.code, "building_id": b.id,
                "building_name": b.name, "tenant_name": o.tenant.full_name, "tenant_id": o.tenant_id, "phone": o.tenant.phone,
                "whatsapp": o.tenant.whatsapp,
                "balance": bal, "months_unpaid": months_unpaid(o),
            })
    late.sort(key=lambda x: -x["balance"])
    items = []
    for b in buildings:
        s = per_b.get(b.id, {"stats": _new_stats(), "occupied": 0, "late": 0, "rooms": 0})
        items.append({"id": b.id, "name": b.name, "address": b.address, "deposit_enabled": b.deposit_enabled, "rooms": s["rooms"], "occupied": s["occupied"],
                      "late": s["late"], "kind": _kind(s["stats"]), "by_type": s["stats"],
                      "collected_month": collected_by_b.get(b.id, 0), "balance_total": balance_by_b.get(b.id, 0)})
    total_rooms = sum(i["rooms"] for i in items)
    collected = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.paid_on >= date.today().replace(day=1))) or 0
    return {
        "stats": {"buildings": len(items), "rooms": total_rooms, "occupied": len(active), "free": total_rooms - len(active),
                  "late": len(late), "total_balance": sum(x["balance"] for x in late), "by_type": total,
                  "collected_month": collected, "expected_month": sum(current_rent(o) for o in active)},
        "buildings": items, "late": late,
    }


@router.post("/buildings", status_code=201)
def create_building(p: BuildingIn, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    b = Building(name=p.name.strip(), address=p.address, deposit_enabled=p.deposit_enabled)
    rents = _resolve(p.rents(), {})
    seen = set()
    for g in p.groups:
        for i in range(g.start, g.start + g.count):
            code = f"{g.prefix.strip().upper()}{i}"
            if code in seen:
                raise HTTPException(409, f"Niveau en double : {code}")
            seen.add(code)
            lv = Level(code=code)
            _fill(lv, g.counts(), rents)
            b.levels.append(lv)
    db.add(b)
    record(db, user, "Immeuble créé", b.name)
    db.commit()
    return {"id": b.id}


@router.get("/buildings/{bid}")
def building_detail(bid: int, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    rooms = [r for lv in b.levels for r in lv.rooms]
    act = _active(db, [r.id for r in rooms])
    stats = _new_stats()
    levels = []
    for lv in b.levels:
        cards = []
        for r in lv.rooms:
            o = act.get(r.id)
            stats[r.type]["total"] += 1
            stats[r.type]["occupied"] += 1 if o else 0
            cards.append({
                "id": r.id, "code": r.code, "type": r.type, "monthly_rent": r.monthly_rent,
                "status": room_status(o), "occupant": o.tenant.full_name if o else None,
                "balance": money(o)[3] if o else 0, "people": (1 + len(o.co_occupants)) if o else 0,
            })
        levels.append({"id": lv.id, "code": lv.code, "rooms": cards})
    return {"id": b.id, "name": b.name, "address": b.address, "deposit_enabled": b.deposit_enabled, "kind": _kind(stats), "by_type": stats, "levels": levels}


@router.get("/buildings/{bid}/stats")
def building_stats(bid: int, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    rooms = [r for lv in b.levels for r in lv.rooms]
    act = _active(db, [r.id for r in rooms])
    by_type = _new_stats()
    status = {"libre": 0, "occupee": 0, "retard": 0}
    late = []
    for r in rooms:
        o = act.get(r.id)
        by_type[r.type]["total"] += 1
        by_type[r.type]["occupied"] += 1 if o else 0
        st = room_status(o)
        status[st] += 1
        if st == "retard":
            t = o.tenant
            late.append({
                "occupancy_id": o.id, "room_id": r.id, "room_code": r.code, "tenant_id": t.id, "tenant_name": t.full_name,
                "phone": t.phone, "whatsapp": t.whatsapp, "balance": money(o)[3], "months_unpaid": months_unpaid(o),
            })
    late.sort(key=lambda x: -x["balance"])
    occs = db.scalars(
        select(Occupancy).join(Room, Occupancy.room_id == Room.id).join(Level, Room.level_id == Level.id).where(Level.building_id == bid)
        .options(selectinload(Occupancy.payments), selectinload(Occupancy.rent_changes))
    ).all()
    today = date.today()
    months = []
    y, m = today.year, today.month
    for _ in range(6):
        months.append((y, m))
        m -= 1
        if m < 1:
            y, m = y - 1, 12
    months.reverse()
    series = []
    for (y, m) in months:
        expected = 0
        collected = 0
        for o in occs:
            if (o.start_date.year, o.start_date.month) <= (y, m) and (o.end_date is None or (o.end_date.year, o.end_date.month) >= (y, m)):
                expected += rent_at(o, y, m)
            collected += sum(p.amount for p in o.payments if (p.paid_on.year, p.paid_on.month) == (y, m))
        series.append({"month": f"{y}-{m:02d}", "expected": expected, "collected": collected})
    return {
        "name": b.name, "deposit_enabled": b.deposit_enabled, "deposits_held": sum(o.deposit for o in act.values()),
        "rooms": len(rooms), "occupied": len(act), "free": len(rooms) - len(act),
        "tenants": len(act), "people": sum(1 + len(o.co_occupants) for o in act.values()),
        "status": status, "by_type": by_type, "kind": _kind(by_type),
        "collected_month": series[-1]["collected"], "expected_month": series[-1]["expected"],
        "balance_total": sum(x["balance"] for x in late), "months": series, "late": late,
    }


@router.get("/buildings/{bid}/occupants")
def building_occupants(bid: int, status: Literal["current", "former", "all"] = "current", q: str = "", db: Session = Depends(get_db)):
    db.get(Building, bid) or _404()
    stmt = (
        select(Occupancy).join(Room, Occupancy.room_id == Room.id).join(Level, Room.level_id == Level.id)
        .where(Level.building_id == bid)
        .options(selectinload(Occupancy.tenant), selectinload(Occupancy.payments), selectinload(Occupancy.rent_changes), selectinload(Occupancy.co_occupants),
                 selectinload(Occupancy.room).selectinload(Room.level))
    )
    if status == "current":
        stmt = stmt.where(Occupancy.end_date.is_(None))
    elif status == "former":
        stmt = stmt.where(Occupancy.end_date.is_not(None))
    needle = q.strip().lower()
    out = []
    for o in db.scalars(stmt).all():
        t = o.tenant
        if needle and needle not in t.full_name.lower() and needle not in t.id_number.lower() and needle not in (t.phone or "").lower():
            continue
        out.append({
            "occupancy_id": o.id, "tenant_id": t.id, "tenant_name": t.full_name, "id_number": t.id_number, "phone": t.phone,
            "room_id": o.room_id, "room_code": o.room.code, "room_type": o.room.type, "level_code": o.room.level.code,
            "start_date": o.start_date.isoformat(), "end_date": o.end_date.isoformat() if o.end_date else None,
            "people": 1 + len(o.co_occupants), "balance": money(o)[3], "current": o.end_date is None,
        })
    if status == "former":
        out.sort(key=lambda x: x["end_date"] or "", reverse=True)
    else:
        out.sort(key=lambda x: (not x["current"], x["room_code"]))
    return out


@router.patch("/buildings/{bid}")
def patch_building(bid: int, p: BuildingPatch, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    if p.name:
        b.name = p.name.strip()
    if p.address is not None:
        b.address = p.address
    if p.deposit_enabled is not None:
        b.deposit_enabled = p.deposit_enabled
    for k in ("owner_name", "owner_id", "owner_phone"):
        v = getattr(p, k)
        if v is not None:
            setattr(b, k, v.strip() or None)
    db.commit()
    return {"ok": True}


@router.delete("/buildings/{bid}", status_code=204)
def delete_building(bid: int, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    b = db.get(Building, bid) or _404()
    if db.scalar(select(func.count(Occupancy.id)).join(Room).join(Level).where(Level.building_id == bid)):
        raise HTTPException(409, "Suppression impossible : cet immeuble a un historique d'occupation.")
    record(db, user, "Immeuble supprimé", b.name)
    db.delete(b)
    db.commit()


@router.post("/buildings/{bid}/levels", status_code=201)
def add_level(bid: int, p: LevelIn, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    code = p.code.strip().upper()
    if any(lv.code == code for lv in b.levels):
        raise HTTPException(409, f"Le niveau {code} existe déjà")
    rents = _resolve(p.rents(), _default_rents(db, bid))
    lv = Level(code=code)
    _fill(lv, p.counts(), rents)
    b.levels.append(lv)
    db.commit()
    return {"id": lv.id}


@router.patch("/levels/{lid}")
def rename_level(lid: int, p: LevelPatch, db: Session = Depends(get_db)):
    lv = db.get(Level, lid) or _404()
    code = p.code.strip().upper()
    if any(x.code == code and x.id != lv.id for x in lv.building.levels):
        raise HTTPException(409, f"Le niveau {code} existe déjà")
    old = lv.code
    for r in lv.rooms:
        suffix = r.code[len(old):]
        if r.code.startswith(old) and suffix.isdigit():
            r.code = f"{code}{suffix}"
    lv.code = code
    db.commit()
    return {"ok": True}


@router.delete("/levels/{lid}", status_code=204)
def delete_level(lid: int, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    lv = db.get(Level, lid) or _404()
    if db.scalar(select(func.count(Occupancy.id)).join(Room).where(Room.level_id == lid)):
        raise HTTPException(409, "Suppression impossible : ce niveau a un historique d'occupation.")
    record(db, user, "Niveau supprimé", f"{lv.building.name} {lv.code}")
    db.delete(lv)
    db.commit()


@router.post("/levels/{lid}/rooms/batch", status_code=201)
def add_rooms(lid: int, p: Fill, db: Session = Depends(get_db)):
    lv = db.get(Level, lid) or _404()
    rents = _resolve(p.rents(), _default_rents(db, lv.building_id))
    added = _fill(lv, p.counts(), rents)
    db.commit()
    return {"added": added}


@router.post("/levels/{lid}/rooms", status_code=201)
def add_room(lid: int, p: RoomIn, db: Session = Depends(get_db)):
    lv = db.get(Level, lid) or _404()
    code = (p.code or "").strip().upper() or f"{lv.code}{_next_number(lv):02d}"
    if any(r.code == code for r in lv.rooms):
        raise HTTPException(409, f"Le code {code} existe déjà dans ce niveau")
    rent = p.monthly_rent if p.monthly_rent is not None else _default_rents(db, lv.building_id)[p.type]
    r = Room(code=code, type=p.type, monthly_rent=rent)
    lv.rooms.append(r)
    db.commit()
    return {"id": r.id, "code": r.code}


@router.patch("/rooms/{rid}")
def patch_room(rid: int, p: RoomPatch, db: Session = Depends(get_db)):
    r = db.get(Room, rid) or _404()
    if p.code:
        code = p.code.strip().upper()
        if any(x.code == code and x.id != r.id for x in r.level.rooms):
            raise HTTPException(409, f"Le code {code} existe déjà dans ce niveau")
        r.code = code
    if p.type:
        r.type = p.type
    if p.monthly_rent is not None:
        r.monthly_rent = p.monthly_rent
    if p.notes is not None:
        r.notes = p.notes
    db.commit()
    return {"ok": True}


@router.delete("/rooms/{rid}", status_code=204)
def delete_room(rid: int, db: Session = Depends(get_db), user: AdminUser = Depends(current_admin)):
    r = db.get(Room, rid) or _404()
    if r.occupancies:
        raise HTTPException(409, "Suppression impossible : ce logement a un historique d'occupation.")
    record(db, user, "Logement supprimé", f"{r.level.building.name} {r.code}")
    db.delete(r)
    db.commit()
