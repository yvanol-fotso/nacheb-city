import random
from datetime import date, timedelta

from sqlalchemy import delete, select

from .config import settings
from .models import (
    AdminUser, AuditLog, Building, CoOccupant, Contact, Document, Level, Occupancy, Payment, RentChange, Room, Tenant,
)
from .security import hash_pw
from .storage import get_storage

TYPE_ORDER = ("chambre", "studio", "appartement")

BUILDINGS = [
    {"name": "Cité Les Manguiers", "address": "Bafoussam, Tamdja", "rents": {"chambre": 30000},
     "levels": [(f"A{i}", {"chambre": 6}) for i in range(5)]},
    {"name": "Résidence Horizon", "address": "Bafoussam, Famla", "rents": {"studio": 55000},
     "levels": [(f"B{i}", {"studio": 5}) for i in range(4)]},
    {"name": "Villa Les Cèdres", "address": "Bafoussam, Djeleng", "rents": {"appartement": 120000},
     "levels": [(f"AP{i}", {"appartement": 3}) for i in range(5)]},
    {"name": "Complexe Baleng II", "address": "Bafoussam, Baleng II", "rents": {"chambre": 28000, "studio": 50000, "appartement": 110000},
     "levels": [("M0", {"chambre": 5, "studio": 1}), ("M1", {"chambre": 5, "appartement": 1}),
                ("M2", {"appartement": 3, "chambre": 1, "studio": 1})]},
    {"name": "Résidence Les Orchidées", "address": "Bafoussam, Kamkop", "deposit": True, "rents": {"studio": 60000, "appartement": 130000},
     "levels": [(f"C{i}", {"studio": 2, "appartement": 1}) for i in range(4)]},
]
FIRST_NAMES = ["Jean", "Paul", "Aïcha", "Carine", "Brice", "Mireille", "Serge", "Estelle", "Hervé", "Nadine", "Alain", "Sandrine",
               "Patrick", "Flore", "Landry", "Josiane", "Cédric", "Rose", "Martial", "Laure", "Boris", "Clarisse", "Ibrahim", "Fatou"]
LAST_NAMES = ["Mbarga", "Tchoua", "Kamga", "Fotso", "Essomba", "Nkeng", "Tagne", "Djoumessi", "Ngassa", "Wamba", "Mbouda", "Kenfack",
              "Talla", "Feukeu", "Nzeukou", "Tchinda", "Bello", "Sandjo", "Pouemi", "Kouam"]
RELATIONS = ["Père", "Mère", "Frère", "Sœur", "Oncle", "Tante", "Ami(e)", "Époux / épouse"]
CO_RELATIONS = ["Époux / épouse", "Fils", "Fille", "Frère", "Sœur"]
METHODS = ["Espèces", "Mobile Money", "Mobile Money", "Virement"]
OCCUPANCY_RATE = {"chambre": 0.7, "studio": 0.6, "appartement": 0.55}


def ensure_admin(db):
    u = db.scalar(select(AdminUser).where(AdminUser.username == settings.admin_username))
    if not u:
        u = AdminUser(username=settings.admin_username, password_hash=hash_pw(settings.admin_password))
        db.add(u)
    elif settings.reset_superadmin_password:
        u.password_hash = hash_pw(settings.admin_password)
        u.token_version = (u.token_version or 0) + 1
    u.role, u.is_active = "super_admin", True
    if settings.superadmin_email:
        u.email = settings.superadmin_email
    db.commit()


def clear_data(db):
    for d in db.scalars(select(Document)).all():
        try:
            get_storage(d.backend).delete(d.key)
        except Exception:
            pass
    for model in (Payment, RentChange, CoOccupant, Occupancy, Contact, Document, Tenant, Room, Level, Building, AuditLog):
        db.execute(delete(model))
    db.commit()


def _month_shift(d: date, k: int) -> date:
    idx = d.year * 12 + d.month - 1 - k
    return date(idx // 12, idx % 12 + 1, 1)


def _months(start: date, stop: date):
    y, m = start.year, start.month
    while (y, m) <= (stop.year, stop.month):
        yield y, m
        m += 1
        if m > 12:
            y, m = y + 1, 1


class _Factory:
    def __init__(self):
        self.rng = random.Random(2026)
        self.used_ids: set[str] = set()
        self.today = date.today()

    def phone(self) -> str:
        return "6" + "".join(str(self.rng.randint(0, 9)) for _ in range(8))

    def tenant(self) -> Tenant:
        r = self.rng
        while True:
            cni = "".join(str(r.randint(0, 9)) for _ in range(9))
            if cni not in self.used_ids:
                self.used_ids.add(cni)
                break
        phone = self.phone()
        roll = r.random()
        whatsapp = phone if roll < 0.7 else self.phone() if roll < 0.85 else None
        t = Tenant(full_name=f"{r.choice(FIRST_NAMES)} {r.choice(LAST_NAMES)}", id_number=cni, id_type="CNI",
                   nationality="Camerounaise", phone=phone, whatsapp=whatsapp)
        for _ in range(r.randint(1, 2)):
            t.contacts.append(Contact(name=f"{r.choice(FIRST_NAMES)} {r.choice(LAST_NAMES)}", phone=self.phone(), relation=r.choice(RELATIONS)))
        return t

    def payment(self, o: Occupancy, y: int, m: int, amount: int):
        r = self.rng
        day = r.randint(1, 10)
        if (y, m) == (self.today.year, self.today.month):
            day = min(day, self.today.day)
        o.payments.append(Payment(amount=amount, paid_on=date(y, m, day), period=f"{y}-{m:02d}", method=r.choice(METHODS), recorded_by="admin_demo"))

    def current_stay(self, room: Room, deposit_on: bool) -> Occupancy:
        r = self.rng
        k = r.randint(1, 11)
        start = _month_shift(self.today, k).replace(day=r.randint(1, 5))
        rent = room.monthly_rent
        o = Occupancy(room=room, tenant=self.tenant(), start_date=start, monthly_rent=rent, deposit=rent if deposit_on else 0)
        raise_from = None
        if k >= 5 and r.random() < 0.15:
            raise_from = _month_shift(start, -3)
            o.rent_changes.append(RentChange(effective_month=raise_from, amount=rent + 5000, created_by="admin_demo"))
        if r.random() < 0.25:
            for _ in range(r.randint(1, 2)):
                o.co_occupants.append(CoOccupant(full_name=f"{r.choice(FIRST_NAMES)} {r.choice(LAST_NAMES)}", relation=r.choice(CO_RELATIONS)))
        roll = r.random()
        months = list(_months(start, self.today))
        skip_last = r.randint(1, 3) if roll > 0.72 and roll <= 0.92 else 0
        for idx, (y, m) in enumerate(months):
            if idx >= len(months) - skip_last:
                break
            amount = rent + 5000 if raise_from and (y, m) >= (raise_from.year, raise_from.month) else rent
            self.payment(o, y, m, amount // 2 if roll > 0.92 and idx == len(months) - 1 else amount)
        if roll > 0.97:
            ny, nm = (self.today.year + (self.today.month == 12), self.today.month % 12 + 1)
            o.payments.append(Payment(amount=rent, paid_on=self.today, period=f"{ny}-{nm:02d}", method="Espèces", recorded_by="admin_demo"))
        return o

    def former_stay(self, room: Room, current_start: date | None, deposit_on: bool) -> Occupancy:
        r = self.rng
        end = (current_start - timedelta(days=r.randint(3, 20))) if current_start else self.today - timedelta(days=r.randint(20, 200))
        start = end - timedelta(days=r.randint(60, 180))
        rent = room.monthly_rent
        o = Occupancy(room=room, tenant=self.tenant(), start_date=start, end_date=end, monthly_rent=rent, deposit=rent if deposit_on else 0,
                      keys_returned=True, deposit_refunded=rent if deposit_on else 0, exit_note="Logement rendu en bon état")
        for y, m in _months(start, end):
            self.payment(o, y, m, rent)
        return o


def seed_demo(db):
    if db.scalar(select(Building.id).limit(1)):
        return
    f = _Factory()
    for spec in BUILDINGS:
        deposit_on = spec.get("deposit", False)
        b = Building(name=spec["name"], address=spec["address"], deposit_enabled=deposit_on)
        for code, counts in spec["levels"]:
            lv = Level(code=code)
            n = 1
            for t in TYPE_ORDER:
                for _ in range(counts.get(t, 0)):
                    lv.rooms.append(Room(code=f"{code}{n:02d}", type=t, monthly_rent=spec["rents"][t]))
                    n += 1
            b.levels.append(lv)
        db.add(b)
        db.flush()
        for lv in b.levels:
            for room in lv.rooms:
                cur = f.current_stay(room, deposit_on) if f.rng.random() < OCCUPANCY_RATE[room.type] else None
                if cur:
                    db.add(cur)
                if f.rng.random() < 0.3:
                    db.add(f.former_stay(room, cur.start_date if cur else None, deposit_on))
    db.commit()
