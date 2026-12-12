from datetime import date, timedelta

from sqlalchemy import select

from .config import settings
from .models import Building, CoOccupant, Contact, Level, Occupancy, Payment, Room, AdminUser, Tenant
from .security import hash_pw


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


def seed_demo(db):
    if db.scalar(select(Building.id).limit(1)):
        return
    b = Building(name="Immeuble X", address="Douala, Akwa")
    for prefix, n, per, typ in (("A", 2, 5, "chambre"), ("B", 2, 4, "studio"), ("AP", 2, 2, "appartement")):
        for i in range(n):
            lv = Level(code=f"{prefix}{i}")
            for r in range(1, per + 1):
                lv.rooms.append(Room(code=f"{lv.code}{r:02d}", type=typ,
                                     monthly_rent={"chambre": 35000, "studio": 60000, "appartement": 120000}[typ]))
            b.levels.append(lv)
    db.add(b)
    db.flush()
    rooms = {r.code: r for lv in b.levels for r in lv.rooms}
    today = date.today()
    first = today.replace(day=1)
    demo = [("A001", "Jean Mbarga", "112233445", "677000001", 4, 4), ("A002", "Aïcha Bello", "556677889", "699000002", 3, 1),
            ("B001", "Paul Essomba", "998877665", "655000003", 2, 2)]
    for code, name, cni, tel, months, paid in demo:
        t = Tenant(full_name=name, id_number=cni, phone=tel, nationality="Camerounaise")
        t.contacts.append(Contact(name=f"Proche de {name.split()[0]}", phone="670000000", relation="Frère"))
        start = (first - timedelta(days=30 * (months - 1))).replace(day=5)
        o = Occupancy(room=rooms[code], tenant=t, start_date=start, monthly_rent=rooms[code].monthly_rent)
        if code == "A002":
            o.co_occupants.append(CoOccupant(full_name="Fatou Bello", relation="Sœur"))
        for k in range(paid):
            o.payments.append(Payment(amount=o.monthly_rent, paid_on=start + timedelta(days=30 * k)))
        db.add(o)
    db.commit()
