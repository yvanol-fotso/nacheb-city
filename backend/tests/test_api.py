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
            {"prefix": "A", "count": 2, "rooms_per_level": 3}, {"prefix": "AP", "count": 1, "rooms_per_level": 1, "type": "appartement"}]}).json()["id"]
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
        assert c0.post("/api/auth/login", data={"username": "admin_demo", "password": "super-secret-1"}).status_code == 200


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
