from tests.conftest import register

PDF = b"%PDF-1.4\n%synthetic test file\n"


def test_register_login_me(client):
    h = register(client)
    assert client.post("/api/auth/register", json={"email": "a@example.com", "password": "StrongPass123",
                                                  "full_name": "X"}).status_code == 409
    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "StrongPass123"})
    assert r.status_code == 200
    assert client.get("/api/auth/me", headers=h).json()["email"] == "a@example.com"
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong"}).status_code == 401


def test_protected_endpoints_require_token(client):
    for path in ("/api/documents", "/api/appointments", "/api/timeline", "/api/profile", "/api/emergency"):
        assert client.get(path).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_upload_validation(client):
    h = register(client)
    bad_ext = client.post("/api/documents/upload", headers=h, files={"file": ("x.exe", b"MZ", "application/octet-stream")})
    assert bad_ext.status_code == 400
    fake_pdf = client.post("/api/documents/upload", headers=h, files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert fake_pdf.status_code == 400
    ok = client.post("/api/documents/upload", headers=h, data={"category": "lab_report"},
                     files={"file": ("report.pdf", PDF, "application/pdf")})
    assert ok.status_code == 201 and ok.json()["category"] == "lab_report"
    assert len(client.get("/api/timeline", headers=h).json()) == 1


def test_document_isolation(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com")
    doc = client.post("/api/documents/upload", headers=a, files={"file": ("r.pdf", PDF, "application/pdf")}).json()
    assert client.get(f"/api/documents/{doc['id']}", headers=b).status_code == 404
    assert client.delete(f"/api/documents/{doc['id']}", headers=b).status_code == 404
    assert client.get("/api/documents", headers=b).json() == []
    assert client.get(f"/api/documents/{doc['id']}", headers=a).status_code == 200


def test_appointment_crud(client):
    h = register(client)
    body = {"doctor_name": "Dr. Demo", "clinic": "Demo Clinic", "scheduled_at": "2099-01-01T10:00:00Z", "notes": "n"}
    created = client.post("/api/appointments", headers=h, json=body)
    assert created.status_code == 201
    aid = created.json()["id"]
    body["doctor_name"] = "Dr. Changed"
    assert client.put(f"/api/appointments/{aid}", headers=h, json=body).json()["doctor_name"] == "Dr. Changed"
    assert len(client.get("/api/appointments?upcoming=true", headers=h).json()) == 1
    assert client.delete(f"/api/appointments/{aid}", headers=h).status_code == 204
    assert client.get("/api/appointments", headers=h).json() == []


def test_sharing_requires_consent_and_ownership(client):
    h = register(client)
    assert client.post("/api/sharing", headers=h, json={"summary_id": "00000000-0000-0000-0000-000000000000",
                                                       "consent": False}).status_code == 400
    assert client.get("/api/sharing/not-a-real-token").status_code == 404


def test_emergency_and_delete_account(client):
    h = register(client)
    r = client.put("/api/emergency", headers=h, json={"contact_name": "Demo Contact", "allergies": "synthetic"})
    assert r.json()["contact_name"] == "Demo Contact" and "not verified" in r.json()["disclaimer"]
    assert client.delete("/api/auth/me", headers=h).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_login_rate_limit(client):
    register(client)
    codes = [client.post("/api/auth/login", json={"email": "a@example.com", "password": "bad"}).status_code
             for _ in range(12)]
    assert codes[0] == 401 and codes[-1] == 429


def test_change_password(client):
    h = register(client)
    wrong = client.put("/api/auth/password", headers=h, json={"current_password": "nope", "new_password": "NewStrong123"})
    assert wrong.status_code == 400
    ok = client.put("/api/auth/password", headers=h, json={"current_password": "StrongPass123", "new_password": "NewStrong123"})
    assert ok.status_code == 204
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "StrongPass123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "NewStrong123"}).status_code == 200
