import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["SEED_DEMO"] = "false"
os.environ["SUPERADMIN_EMAIL"] = "root@example.com"

from datetime import date

from fastapi.testclient import TestClient

from app.main import app


def client():
    c = TestClient(app)
    r = c.post("/api/auth/login", data={"username": "admin_demo", "password": "admin1234"})
    assert r.status_code == 200
    c.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return c


def test_auth_required():
    with TestClient(app) as c:
        assert c.get("/api/dashboard").status_code == 401
        assert c.post("/api/auth/login", data={"username": "x", "password": "y"}).status_code == 401


def test_full_flow():
    with TestClient(app):
        pass
    with TestClient(app) as _:
        c = client()
        bid = c.post("/api/buildings", json={"name": "X", "groups": [
            {"prefix": "A", "count": 2, "chambres": 3}, {"prefix": "AP", "count": 1, "appartements": 1}]}).json()["id"]
        b = c.get(f"/api/buildings/{bid}").json()
        assert [lv["code"] for lv in b["levels"]] == ["A0", "A1", "AP0"]
        assert [r["code"] for r in b["levels"][0]["rooms"]] == ["A001", "A002", "A003"]
        new = c.post(f"/api/levels/{b['levels'][0]['id']}/rooms", json={}).json()
        assert new["code"] == "A004"
        rid = b["levels"][0]["rooms"][0]["id"]
        start = date.today().replace(day=1)
        res = c.post(f"/api/rooms/{rid}/occupancies", json={
            "tenant": {"full_name": "Jean Test", "id_number": "123456", "phone": "677", "contacts": [{"name": "Maman", "phone": "699"}]},
            "start_date": start.isoformat(), "monthly_rent": 30000, "co_occupants": [{"full_name": "Fils Test"}]})
        assert res.status_code == 201
        oid, tid = res.json()["id"], res.json()["tenant_id"]
        assert c.post(f"/api/rooms/{rid}/occupancies", json={"tenant_id": tid, "start_date": start.isoformat(), "monthly_rent": 1}).status_code == 409
        room = c.get(f"/api/rooms/{rid}").json()
        assert room["current"]["balance"] == 30000 and len(room["current"]["co_occupants"]) == 1
        assert c.get("/api/dashboard").json()["stats"]["late"] == 1
        c.post(f"/api/occupancies/{oid}/payments", json={"amount": 30000})
        assert c.get(f"/api/rooms/{rid}").json()["current"]["balance"] == 0
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
        assert c.post(f"/api/tenants/{tid}/documents", data={"side": "recto"}, files={"file": ("cni.png", png, "image/png")}).status_code == 201
        assert c.post(f"/api/tenants/{tid}/documents", data={"side": "recto"}, files={"file": ("x.png", b"nope", "image/png")}).status_code == 415
        doc = c.get(f"/api/tenants/{tid}").json()["documents"][0]
        assert c.get(f"/api/documents/{doc['id']}/file").content == png
        assert c.post(f"/api/occupancies/{oid}/checkout", json={}).status_code == 200
        assert c.get(f"/api/rooms/{rid}").json()["current"] is None
        r2 = c.post(f"/api/rooms/{rid}/occupancies", json={
            "tenant": {"full_name": "Marie Test", "id_number": "999", "contacts": [{"name": "Papa", "phone": "655"}]},
            "start_date": date.today().isoformat(), "monthly_rent": 30000})
        assert r2.status_code == 201
        assert len(c.get(f"/api/rooms/{rid}").json()["history"]) == 1
        assert c.delete(f"/api/rooms/{rid}").status_code == 409


def test_super_admin_and_password_reset(monkeypatch):
    import re
    from app import passwords
    mails = []
    monkeypatch.setattr(passwords, "send_mail", lambda to, subject, body: mails.append((to, body)) or True)
    with TestClient(app) as c0:
        c = client()
        me = c.get("/api/auth/me").json()
        assert me["role"] == "super_admin" and me["email"] == "root@example.com"
        r = c.post("/api/admins", json={"username": "gestionnaire", "email": "g@example.com", "password": "motdepasse1"})
        assert r.status_code == 201 and r.json()["role"] == "admin"
        aid = r.json()["id"]
        assert c.post("/api/admins", json={"username": "x1x", "password": "court"}).status_code == 422
        a = c0.post("/api/auth/login", data={"username": "gestionnaire", "password": "motdepasse1"}).json()
        ah = {"Authorization": f"Bearer {a['access_token']}"}
        assert a["role"] == "admin"
        assert c0.get("/api/admins", headers=ah).status_code == 403
        assert c0.get("/api/dashboard", headers=ah).status_code == 200
        assert c.post(f"/api/admins/{aid}/reset-password", json={"password": "nouveau-mdp-9"}).status_code == 200
        assert c0.get("/api/dashboard", headers=ah).status_code == 401
        assert c0.post("/api/auth/login", data={"username": "gestionnaire", "password": "motdepasse1"}).status_code == 401
        assert c0.post("/api/auth/login", data={"username": "gestionnaire", "password": "nouveau-mdp-9"}).status_code == 200
        c.patch(f"/api/admins/{aid}", json={"is_active": False})
        assert c0.post("/api/auth/login", data={"username": "gestionnaire", "password": "nouveau-mdp-9"}).status_code == 403
        old = c.headers["Authorization"]
        assert c0.post("/api/auth/forgot-password", json={"identifier": "inconnu"}).status_code == 200
        assert not mails
        assert c0.post("/api/auth/forgot-password", json={"identifier": "root@example.com"}).status_code == 200
        to, body = mails[-1]
        assert to == "root@example.com"
        token = re.search(r"token=([\w-]+)", body).group(1)
        assert c0.post("/api/auth/reset-password", json={"token": token, "new_password": "court"}).status_code == 422
        assert c0.post("/api/auth/reset-password", json={"token": token, "new_password": "super-secret-1"}).status_code == 200
        assert c0.post("/api/auth/reset-password", json={"token": token, "new_password": "super-secret-2"}).status_code == 400
        assert c0.get("/api/dashboard", headers={"Authorization": old}).status_code == 401
        final = c0.post("/api/auth/login", data={"username": "admin_demo", "password": "super-secret-1"})
        assert final.status_code == 200
        back = c0.post("/api/auth/change-password", headers={"Authorization": f"Bearer {final.json()['access_token']}"},
                       json={"current_password": "super-secret-1", "new_password": "admin1234"})
        assert back.status_code == 200


def test_mail_provider_selection(monkeypatch):
    from app import mailer
    s = mailer.settings
    for k, v in dict(mail_provider="auto", resend_api_key="", smtp_host="").items():
        monkeypatch.setattr(s, k, v)
    assert mailer.provider() == "log"
    monkeypatch.setattr(s, "smtp_host", "smtp.example.com")
    assert mailer.provider() == "smtp"
    monkeypatch.setattr(s, "resend_api_key", "re_x")
    assert mailer.provider() == "resend"
    monkeypatch.setattr(s, "mail_provider", "smtp")
    assert mailer.provider() == "smtp"
    calls = []
    monkeypatch.setattr(mailer, "_smtp", lambda *a: calls.append(a))
    monkeypatch.setattr(mailer, "_resend", lambda *a: calls.append("resend!"))
    assert mailer.send_mail("a@b.co", "s", "b") is True and calls == [("a@b.co", "s", "b")]


def test_mixed_levels_and_departure():
    with TestClient(app):
        c = client()
        bid = c.post("/api/buildings", json={
            "name": "Mixte", "address": "Bafoussam, Baleng II", "rent_chambre": 30000, "rent_appartement": 90000,
            "groups": [{"prefix": "C", "count": 1, "chambres": 2, "appartements": 2}]}).json()["id"]
        b = c.get(f"/api/buildings/{bid}").json()
        lv = b["levels"][0]
        assert [(r["code"], r["type"], r["monthly_rent"]) for r in lv["rooms"]] == [
            ("C001", "chambre", 30000), ("C002", "chambre", 30000), ("C003", "appartement", 90000), ("C004", "appartement", 90000)]
        assert b["kind"] == "mixte" and b["by_type"]["appartement"]["total"] == 2
        assert c.post(f"/api/levels/{lv['id']}/rooms/batch", json={"studios": 1, "chambres": 1}).json()["added"] == 2
        codes = {r["code"]: (r["type"], r["monthly_rent"]) for r in c.get(f"/api/buildings/{bid}").json()["levels"][0]["rooms"]}
        assert codes["C005"] == ("chambre", 30000) and codes["C006"] == ("studio", 0)
        assert c.patch(f"/api/levels/{lv['id']}", json={"code": "d0"}).status_code == 200
        rooms = c.get(f"/api/buildings/{bid}").json()["levels"][0]["rooms"]
        assert rooms[0]["code"] == "D001"
        rid = rooms[0]["id"]
        start = date.today().replace(day=1)
        res = c.post(f"/api/rooms/{rid}/occupancies", json={
            "tenant": {"full_name": "Alice Mixte", "id_number": "T-MIXTE-1", "contacts": [{"name": "Mère", "phone": "699"}]},
            "start_date": start.isoformat(), "monthly_rent": 30000})
        oid, tid = res.json()["id"], res.json()["tenant_id"]
        st = c.get(f"/api/occupancies/{oid}/settlement").json()
        assert st["months"] == 1 and st["due"] == 30000 and st["balance"] == 30000
        dash = c.get("/api/dashboard").json()
        assert dash["stats"]["by_type"]["chambre"]["occupied"] >= 1
        assert c.post(f"/api/occupancies/{oid}/checkout", json={"keys_returned": True, "exit_note": "RAS"}).status_code == 200
        room = c.get(f"/api/rooms/{rid}").json()
        assert room["current"] is None and room["history"][0]["keys_returned"] is True
        early = (start.replace(day=1) - __import__("datetime").timedelta(days=30)).isoformat()
        again = {"tenant_id": tid, "start_date": early, "monthly_rent": 30000}
        assert c.post(f"/api/rooms/{rid}/occupancies", json=again).status_code == 409
        assert c.post(f"/api/occupancies/{oid}/reopen").status_code == 200
        assert c.get(f"/api/rooms/{rid}").json()["current"]["id"] == oid
        cur = c.get(f"/api/buildings/{bid}/occupants?status=current").json()
        assert len(cur) == 1 and cur[0]["room_code"] == "D001"
        assert c.get(f"/api/buildings/{bid}/occupants?status=former").json() == []
        rows = c.get(f"/api/tenants?building_id={bid}").json()
        assert len(rows) == 1 and rows[0]["building_name"] == "Mixte" and rows[0]["status"] == "current"
        assert c.get("/api/tenants?building_id=999999").json() == []
        assert c.patch(f"/api/tenants/{tid}", json={"full_name": "Alice M.", "phone": "670"}).status_code == 200
        assert c.get(f"/api/tenants/{tid}").json()["full_name"] == "Alice M."


def test_receipt_report_audit_and_deposit():
    with TestClient(app):
        c = client()
        bid = c.post("/api/buildings", json={"name": "Caisse", "address": "Bafoussam", "rent_chambre": 20000, "deposit_enabled": True,
                                             "groups": [{"prefix": "K", "count": 1, "chambres": 1}]}).json()["id"]
        rid = c.get(f"/api/buildings/{bid}").json()["levels"][0]["rooms"][0]["id"]
        oid = c.post(f"/api/rooms/{rid}/occupancies", json={
            "tenant": {"full_name": "Bob Caisse", "id_number": "T-CAISSE-1", "contacts": [{"name": "Père", "phone": "699"}]},
            "start_date": date.today().isoformat(), "monthly_rent": 20000, "deposit": 20000}).json()["id"]
        pid = c.post(f"/api/occupancies/{oid}/payments", json={"amount": 20000, "method": "Espèces"}).json()["id"]
        rc = c.get(f"/api/payments/{pid}/receipt").json()
        assert rc["building_name"] == "Caisse" and rc["amount"] == 20000 and rc["recorded_by"] == "admin_demo" and rc["balance"] == 0
        month = date.today().strftime("%Y-%m")
        csv_text = c.get(f"/api/reports/payments.csv?month={month}&building_id={bid}").text
        assert "Bob Caisse" in csv_text and csv_text.startswith("\ufeffDate;Immeuble")
        stats = c.get("/api/dashboard").json()["stats"]
        assert stats["collected_month"] >= 20000 and stats["expected_month"] >= 20000
        assert c.post(f"/api/occupancies/{oid}/checkout", json={"deposit_refunded": 15000, "keys_returned": True}).status_code == 200
        assert c.get(f"/api/rooms/{rid}").json()["history"][0]["deposit_refunded"] == 15000
        actions = [e["action"] for e in c.get("/api/audit").json()]
        assert {"Immeuble créé", "Entrée", "Versement", "Départ"} <= set(actions)
        assert c.delete(f"/api/payments/{pid}").status_code == 204
        assert c.get("/api/audit?q=supprimé").json()[0]["action"] == "Versement supprimé"


def test_rent_increase_keeps_past_and_whatsapp():
    with TestClient(app):
        c = client()
        today = date.today()
        y, m = today.year, today.month - 2
        if m < 1:
            y, m = y - 1, m + 12
        start = date(y, m, 1)
        bid = c.post("/api/buildings", json={"name": "Loyer", "rent_chambre": 25000,
                                             "groups": [{"prefix": "L", "count": 1, "chambres": 1}]}).json()["id"]
        rid = c.get(f"/api/buildings/{bid}").json()["levels"][0]["rooms"][0]["id"]
        res = c.post(f"/api/rooms/{rid}/occupancies", json={
            "tenant": {"full_name": "Carl Loyer", "id_number": "T-LOYER-1", "phone": "677", "whatsapp": "678",
                       "contacts": [{"name": "Mère", "phone": "699"}]},
            "start_date": start.isoformat(), "monthly_rent": 25000})
        oid, tid = res.json()["id"], res.json()["tenant_id"]
        assert c.get(f"/api/tenants/{tid}").json()["whatsapp"] == "678"
        assert c.get(f"/api/rooms/{rid}").json()["current"]["due"] == 75000
        cur = today.strftime("%Y-%m")
        assert c.post(f"/api/occupancies/{oid}/rent-changes", json={"amount": 30000, "effective_month": cur}).status_code == 201
        occ = c.get(f"/api/rooms/{rid}").json()["current"]
        assert occ["due"] == 25000 + 25000 + 30000 and occ["monthly_rent"] == 30000 and occ["initial_rent"] == 25000
        before = f"{start.year - 1}-01"
        assert c.post(f"/api/occupancies/{oid}/rent-changes", json={"amount": 1, "effective_month": before}).status_code == 422
        st = c.get(f"/api/occupancies/{oid}/settlement").json()
        assert st["due"] == 80000
        cid = occ["rent_changes"][0]["id"]
        assert c.delete(f"/api/rent-changes/{cid}").status_code == 204
        assert c.get(f"/api/rooms/{rid}").json()["current"]["due"] == 75000
        assert c.patch(f"/api/buildings/{bid}", json={"owner_name": "M. Bailleur", "owner_id": "123", "owner_phone": "670"}).status_code == 200
        detail = c.get(f"/api/occupancies/{oid}").json()
        assert detail["owner"]["name"] == "M. Bailleur" and detail["tenant"]["whatsapp"] == "678"
        late = [x for x in c.get("/api/dashboard").json()["late"] if x["tenant_id"] == tid]
        assert late and late[0]["whatsapp"] == "678"


def test_seed_and_clear():
    from app.db import SessionLocal
    from app.seed import clear_data, seed_demo
    with TestClient(app):
        with SessionLocal() as db:
            clear_data(db)
            seed_demo(db)
        c = client()
        items = c.get("/api/dashboard").json()["buildings"]
        kinds = {i["name"]: (i["kind"], i["rooms"]) for i in items}
        assert kinds["Cité Les Manguiers"] == ("chambre", 30)
        assert kinds["Résidence Horizon"] == ("studio", 20)
        assert kinds["Villa Les Cèdres"] == ("appartement", 15)
        assert kinds["Complexe Baleng II"][0] == "mixte"
        assert kinds["Résidence Les Orchidées"] == ("mixte", 12)
        assert {i["name"] for i in items if i["deposit_enabled"]} == {"Résidence Les Orchidées"}
        assert any(i["late"] for i in items) and any(i["collected_month"] for i in items)
        st = c.get(f"/api/buildings/{items[0]['id']}/stats").json()
        assert len(st["months"]) == 6 and st["rooms"] == 30 and sum(st["status"].values()) == 30
        assert st["late"] == sorted(st["late"], key=lambda x: -x["balance"])
        with SessionLocal() as db:
            clear_data(db)
        assert c.get("/api/dashboard").json()["buildings"] == []


def test_deposit_toggle():
    with TestClient(app):
        c = client()
        bid = c.post("/api/buildings", json={"name": "SansCaution", "rent_chambre": 20000,
                                             "groups": [{"prefix": "S", "count": 1, "chambres": 2}]}).json()["id"]
        rooms = c.get(f"/api/buildings/{bid}").json()["levels"][0]["rooms"]
        assert c.get(f"/api/buildings/{bid}").json()["deposit_enabled"] is False
        body = {"tenant": {"full_name": "Dina Sans", "id_number": "T-DEP-1", "contacts": [{"name": "Père", "phone": "699"}]},
                "start_date": date.today().isoformat(), "monthly_rent": 20000, "deposit": 20000}
        oid = c.post(f"/api/rooms/{rooms[0]['id']}/occupancies", json=body).json()["id"]
        assert c.get(f"/api/rooms/{rooms[0]['id']}").json()["current"]["deposit"] == 0
        assert c.patch(f"/api/occupancies/{oid}", json={"deposit": 5000}).status_code == 200
        assert c.get(f"/api/rooms/{rooms[0]['id']}").json()["current"]["deposit"] == 0
        assert c.get(f"/api/rooms/{rooms[0]['id']}").json()["room"]["deposit_enabled"] is False
        assert c.patch(f"/api/buildings/{bid}", json={"deposit_enabled": True}).status_code == 200
        body["tenant"] = {"full_name": "Eric Avec", "id_number": "T-DEP-2", "contacts": [{"name": "Mère", "phone": "698"}]}
        oid2 = c.post(f"/api/rooms/{rooms[1]['id']}/occupancies", json=body).json()["id"]
        assert c.get(f"/api/rooms/{rooms[1]['id']}").json()["current"]["deposit"] == 20000
        st = c.get(f"/api/buildings/{bid}/stats").json()
        assert st["deposit_enabled"] is True and st["deposits_held"] == 20000
        assert c.post(f"/api/occupancies/{oid2}/checkout", json={"deposit_refunded": 99999}).status_code == 200
        assert c.get(f"/api/rooms/{rooms[1]['id']}").json()["history"][0]["deposit_refunded"] == 20000
