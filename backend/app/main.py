import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError

from .config import settings
from .db import SessionLocal, engine
from .models import Base
from .routers import admins, auth, buildings, occupancies, tenants
from .seed import ensure_admin, seed_demo

log = logging.getLogger("nacheb")


def ensure_columns():
    insp = inspect(engine)
    if "admin_users" not in insp.get_table_names():
        return
    have = {c["name"] for c in insp.get_columns("admin_users")}
    adds = {"email": "VARCHAR(200)", "role": "VARCHAR(20) NOT NULL DEFAULT 'admin'",
            "is_active": "BOOLEAN NOT NULL DEFAULT TRUE", "token_version": "INTEGER NOT NULL DEFAULT 0"}
    with engine.begin() as conn:
        for col, ddl in adds.items():
            if col not in have:
                conn.execute(text(f"ALTER TABLE admin_users ADD COLUMN {col} {ddl}"))


def init_db(retries: int = 30):
    for attempt in range(retries):
        try:
            Base.metadata.create_all(engine)
            ensure_columns()
            break
        except OperationalError as e:
            cause = str(getattr(e, "orig", e)).strip().splitlines()[0]
            log.warning("Base indisponible (%s) — essai %s/%s", cause, attempt + 1, retries)
            time.sleep(2)
    else:
        raise RuntimeError("Impossible de joindre la base de données")
    if not settings.superadmin_email:
        log.warning("SUPERADMIN_EMAIL non défini : la réinitialisation du mot de passe par email est impossible.")
    with SessionLocal() as db:
        ensure_admin(db)
        if settings.seed_demo:
            seed_demo(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Nacheb City — Gestion locative", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
for r in (auth.router, admins.router, buildings.router, occupancies.router, tenants.router):
    app.include_router(r)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}
