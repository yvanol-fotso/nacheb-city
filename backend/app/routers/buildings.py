from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import Building, Level, Occupancy, Room
from ..security import current_admin
from ..services import money, months_unpaid, room_status

router = APIRouter(prefix="/api", tags=["immeubles"], dependencies=[Depends(current_admin)])
RoomType = Literal["chambre", "appartement", "studio"]


class Group(BaseModel):
    prefix: str = Field(min_length=1, max_length=10)
    count: int = Field(ge=1, le=50)
    rooms_per_level: int = Field(ge=0, le=100)
    type: RoomType = "chambre"
    start: int = Field(0, ge=0)


class BuildingIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    address: str | None = None
    groups: list[Group] = []


class BuildingPatch(BaseModel):
    name: str | None = None
    address: str | None = None


class LevelIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    rooms_count: int = Field(0, ge=0, le=100)
    type: RoomType = "chambre"


class RoomIn(BaseModel):
    code: str | None = None
    type: RoomType = "chambre"
    monthly_rent: int = Field(0, ge=0)


class RoomPatch(BaseModel):
    code: str | None = None
    type: RoomType | None = None
    monthly_rent: int | None = Field(None, ge=0)
    notes: str | None = None


def _fill(level: Level, n: int, rtype: str):
    for i in range(1, n + 1):
        level.rooms.append(Room(code=f"{level.code}{i:02d}", type=rtype))


def _active(db: Session, room_ids: list[int]) -> dict[int, Occupancy]:
    if not room_ids:
        return {}
    rows = db.scalars(
        select(Occupancy).where(Occupancy.room_id.in_(room_ids), Occupancy.end_date.is_(None))
        .options(selectinload(Occupancy.tenant), selectinload(Occupancy.payments), selectinload(Occupancy.co_occupants))
    ).all()
    return {o.room_id: o for o in rows}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    buildings = db.scalars(select(Building).order_by(Building.id)).all()
    counts = dict(db.execute(select(Level.building_id, func.count(Room.id)).join(Room, Room.level_id == Level.id).group_by(Level.building_id)).all())
    active = db.scalars(
        select(Occupancy).where(Occupancy.end_date.is_(None)).options(
            selectinload(Occupancy.tenant), selectinload(Occupancy.payments),
            selectinload(Occupancy.room).selectinload(Room.level).selectinload(Level.building))
    ).all()
    per_b: dict[int, dict] = {}
    late = []
    for o in active:
        b = o.room.level.building
        s = per_b.setdefault(b.id, {"occupied": 0, "late": 0})
        s["occupied"] += 1
        bal = money(o)[3]
        if bal > 0:
            s["late"] += 1
            late.append({
                "occupancy_id": o.id, "room_id": o.room_id, "room_code": o.room.code, "building_id": b.id,
                "building_name": b.name, "tenant_name": o.tenant.full_name, "phone": o.tenant.phone,
                "balance": bal, "months_unpaid": months_unpaid(o),
            })
    late.sort(key=lambda x: -x["balance"])
    items = [
        {"id": b.id, "name": b.name, "address": b.address, "rooms": counts.get(b.id, 0),
         "occupied": per_b.get(b.id, {}).get("occupied", 0), "late": per_b.get(b.id, {}).get("late", 0)}
        for b in buildings
    ]
    total_rooms = sum(i["rooms"] for i in items)
    return {
        "stats": {"buildings": len(items), "rooms": total_rooms, "occupied": len(active),
                  "free": total_rooms - len(active), "late": len(late), "total_balance": sum(x["balance"] for x in late)},
        "buildings": items, "late": late,
    }


@router.post("/buildings", status_code=201)
def create_building(p: BuildingIn, db: Session = Depends(get_db)):
    b = Building(name=p.name.strip(), address=p.address)
    seen = set()
    for g in p.groups:
        for i in range(g.start, g.start + g.count):
            code = f"{g.prefix.strip().upper()}{i}"
            if code in seen:
                raise HTTPException(409, f"Niveau en double : {code}")
            seen.add(code)
            lv = Level(code=code)
            _fill(lv, g.rooms_per_level, g.type)
            b.levels.append(lv)
    db.add(b)
    db.commit()
    return {"id": b.id}


@router.get("/buildings/{bid}")
def building_detail(bid: int, db: Session = Depends(get_db)):
    b = db.get(Building, bid)
    if not b:
        raise HTTPException(404, "Immeuble introuvable")
    rooms = [r for lv in b.levels for r in lv.rooms]
    act = _active(db, [r.id for r in rooms])
    levels = []
    for lv in b.levels:
        cards = []
        for r in lv.rooms:
            o = act.get(r.id)
            cards.append({
                "id": r.id, "code": r.code, "type": r.type, "monthly_rent": r.monthly_rent,
                "status": room_status(o), "occupant": o.tenant.full_name if o else None,
                "balance": money(o)[3] if o else 0, "people": (1 + len(o.co_occupants)) if o else 0,
            })
        levels.append({"id": lv.id, "code": lv.code, "rooms": cards})
    return {"id": b.id, "name": b.name, "address": b.address, "levels": levels}


@router.patch("/buildings/{bid}")
def patch_building(bid: int, p: BuildingPatch, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    if p.name:
        b.name = p.name.strip()
    if p.address is not None:
        b.address = p.address
    db.commit()
    return {"ok": True}


@router.delete("/buildings/{bid}", status_code=204)
def delete_building(bid: int, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    if db.scalar(select(func.count(Occupancy.id)).join(Room).join(Level).where(Level.building_id == bid)):
        raise HTTPException(409, "Suppression impossible : cet immeuble a un historique d'occupation.")
    db.delete(b)
    db.commit()


@router.post("/buildings/{bid}/levels", status_code=201)
def add_level(bid: int, p: LevelIn, db: Session = Depends(get_db)):
    b = db.get(Building, bid) or _404()
    code = p.code.strip().upper()
    if any(lv.code == code for lv in b.levels):
        raise HTTPException(409, f"Le niveau {code} existe déjà")
    lv = Level(code=code)
    _fill(lv, p.rooms_count, p.type)
    b.levels.append(lv)
    db.commit()
    return {"id": lv.id}


@router.delete("/levels/{lid}", status_code=204)
def delete_level(lid: int, db: Session = Depends(get_db)):
    lv = db.get(Level, lid) or _404()
    if db.scalar(select(func.count(Occupancy.id)).join(Room).where(Room.level_id == lid)):
        raise HTTPException(409, "Suppression impossible : ce niveau a un historique d'occupation.")
    db.delete(lv)
    db.commit()


@router.post("/levels/{lid}/rooms", status_code=201)
def add_room(lid: int, p: RoomIn, db: Session = Depends(get_db)):
    lv = db.get(Level, lid) or _404()
    code = (p.code or "").strip().upper()
    if not code:
        nums = []
        for r in lv.rooms:
            suffix = r.code[len(lv.code):]
            if r.code.startswith(lv.code) and suffix.isdigit():
                nums.append(int(suffix))
        code = f"{lv.code}{(max(nums) + 1 if nums else 1):02d}"
    if any(r.code == code for r in lv.rooms):
        raise HTTPException(409, f"Le code {code} existe déjà dans ce niveau")
    r = Room(code=code, type=p.type, monthly_rent=p.monthly_rent)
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
def delete_room(rid: int, db: Session = Depends(get_db)):
    r = db.get(Room, rid) or _404()
    if r.occupancies:
        raise HTTPException(409, "Suppression impossible : cette chambre a un historique d'occupation.")
    db.delete(r)
    db.commit()


def _404():
    raise HTTPException(404, "Introuvable")
