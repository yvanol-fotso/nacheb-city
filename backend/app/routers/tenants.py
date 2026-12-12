from urllib.parse import quote
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Contact, Document, Tenant
from ..security import current_admin
from ..services import occ_out, tenant_out
from ..storage import active_storage, get_storage
from .occupancies import ContactIn

router = APIRouter(prefix="/api", tags=["locataires"], dependencies=[Depends(current_admin)])
ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}
MAGIC = {"image/jpeg": b"\xff\xd8", "image/png": b"\x89PNG", "image/webp": b"RIFF", "application/pdf": b"%PDF"}


class TenantPatch(BaseModel):
    phone: str | None = None
    nationality: str | None = None
    contacts: list[ContactIn] | None = None


@router.get("/tenants")
def list_tenants(q: str = "", db: Session = Depends(get_db)):
    stmt = select(Tenant).order_by(Tenant.full_name)
    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Tenant.full_name.ilike(like), Tenant.id_number.ilike(like), Tenant.phone.ilike(like)))
    out = []
    for t in db.scalars(stmt.limit(200)).all():
        cur = next((o for o in t.occupancies if o.end_date is None), None)
        out.append({"id": t.id, "full_name": t.full_name, "id_number": t.id_number, "phone": t.phone,
                    "current_room": cur.room.code if cur else None, "current_room_id": cur.room_id if cur else None,
                    "building_name": cur.room.level.building.name if cur else None, "stays": len(t.occupancies)})
    return out


@router.get("/tenants/{tid}")
def tenant_detail(tid: int, db: Session = Depends(get_db)):
    t = db.get(Tenant, tid)
    if not t:
        raise HTTPException(404, "Locataire introuvable")
    return {**tenant_out(t), "occupancies": [occ_out(o) for o in t.occupancies]}


@router.patch("/tenants/{tid}")
def patch_tenant(tid: int, p: TenantPatch, db: Session = Depends(get_db)):
    t = db.get(Tenant, tid)
    if not t:
        raise HTTPException(404, "Locataire introuvable")
    if p.phone is not None:
        t.phone = p.phone
    if p.nationality is not None:
        t.nationality = p.nationality
    if p.contacts is not None:
        if not p.contacts:
            raise HTTPException(422, "Au moins un proche est requis")
        t.contacts.clear()
        t.contacts.extend(Contact(**c.model_dump()) for c in p.contacts)
    db.commit()
    return {"ok": True}


@router.post("/tenants/{tid}/documents", status_code=201)
async def upload_document(tid: int, side: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    t = db.get(Tenant, tid)
    if not t:
        raise HTTPException(404, "Locataire introuvable")
    if side not in ("recto", "verso"):
        raise HTTPException(422, "side doit valoir recto ou verso")
    ct = file.content_type or ""
    if ct not in ALLOWED:
        raise HTTPException(415, "Format accepté : JPG, PNG, WebP ou PDF")
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Fichier trop volumineux (max {settings.max_upload_mb} Mo)")
    if not data.startswith(MAGIC[ct]):
        raise HTTPException(415, "Le contenu du fichier ne correspond pas à son type")
    st = active_storage()
    key = f"tenants/{tid}/{side}-{uuid4().hex}{ALLOWED[ct]}"
    st.put(key, data, ct)
    doc = Document(tenant_id=tid, side=side, backend=st.name, key=key, filename=file.filename or key, content_type=ct)
    db.add(doc)
    db.commit()
    return {"id": doc.id, "backend": st.name}


@router.get("/documents/{did}/file")
def download_document(did: int, db: Session = Depends(get_db)):
    doc = db.get(Document, did)
    if not doc:
        raise HTTPException(404, "Document introuvable")
    try:
        data = get_storage(doc.backend).get(doc.key)
    except FileNotFoundError:
        raise HTTPException(404, "Fichier absent du stockage")
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    return Response(data, media_type=doc.content_type,
                    headers={"Content-Disposition": f"inline; filename*=UTF-8''{quote(doc.filename)}", "Cache-Control": "private, no-store"})
