from app.core.database import get_db
from app.main import app
from app.models import SharingPermission
from datetime import datetime, timedelta, timezone
from tests.conftest import register
from tests.test_ai import upload

MARCH = ["Report date: 2026-03-12", "Hemoglobin | 12.8 | g/dL | 13.0-17.0", "Follow up after 3 months"]
SEPT = ["Report date: 2026-09-05", "Hemoglobin | 13.6 | g/dL | 13.0-17.0"]


def two_docs(client, h):
    a = upload(client, h, "sept.pdf", SEPT)
    b = upload(client, h, "march.pdf", MARCH)
    return a, b


def test_visit_ready_summary_content(client):
    h = register(client)
    a, b = two_docs(client, h)
    r = client.post("/api/ai/visit-ready", headers=h, json={"document_ids": [a["id"], b["id"]]})
    assert r.status_code == 200
    s = r.json()
    assert s["is_demo"] is True and s["kind"] == "visit_ready"
    c = s["content"]
    assert c.index("march.pdf") < c.index("sept.pdf")                       # date order, not upload order
    assert "Hemoglobin: 12.8 g/dL (march.pdf) -> 13.6 g/dL (sept.pdf)" in c
    assert "Difference between first and last: +0.80" in c
    assert "Follow up after 3 months" in c and "march.pdf, page 1" in c
    assert "below printed range" in c and "What does this mean for me?" in c
    assert "## Missing or unclear information" in c and "does not interpret results" in c
    assert len(client.get("/api/ai/summaries", headers=h).json()) == 1


def test_no_follow_up_and_no_values_are_stated_honestly(client):
    h = register(client)
    d = upload(client, h, "plain.pdf", ["Patient was seen today for a general check"])
    c = client.post("/api/ai/visit-ready", headers=h, json={"document_ids": [d["id"]]}).json()["content"]
    assert "No follow-up instructions were found" in c and "No test values could be read" in c
    assert "no clear date found" in c


def test_visit_ready_is_isolated_per_user(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com")
    doc = upload(client, a, "x.pdf", SEPT)
    assert client.post("/api/ai/visit-ready", headers=b, json={"document_ids": [doc["id"]]}).status_code == 404
    sid = client.post("/api/ai/visit-ready", headers=a, json={"document_ids": [doc["id"]]}).json()["id"]
    assert client.get(f"/api/ai/summaries/{sid}", headers=b).status_code == 404
    assert client.put(f"/api/ai/summaries/{sid}", headers=b, json={"content": "x"}).status_code == 404
    assert client.get(f"/api/ai/summaries/{sid}/pdf", headers=b).status_code == 404
    assert client.get("/api/ai/summaries", headers=b).json() == []


def test_edit_and_pdf_download(client):
    h = register(client)
    d = upload(client, h, "x.pdf", SEPT)
    sid = client.post("/api/ai/visit-ready", headers=h, json={"document_ids": [d["id"]]}).json()["id"]
    edited = client.put(f"/api/ai/summaries/{sid}", headers=h, json={"content": "## My notes\n- Ask about iron & diet <test>"})
    assert edited.json()["content"].startswith("## My notes")
    pdf = client.get(f"/api/ai/summaries/{sid}/pdf", headers=h)
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF")
    client.put(f"/api/ai/summaries/{sid}", headers=h, json={"content": "## \u0939\u093f\u0928\u094d\u0926\u0940\n- \u0939\u0940\u092e\u094b\u0917\u094d\u0932\u094b\u092c\u093f\u0928"})
    assert client.get(f"/api/ai/summaries/{sid}/pdf", headers=h).status_code == 422


def test_sharing_flow_with_consent_expiry_and_revoke(client):
    h = register(client)
    d = upload(client, h, "x.pdf", SEPT)
    sid = client.post("/api/ai/visit-ready", headers=h, json={"document_ids": [d["id"]]}).json()["id"]
    body = {"summary_id": sid, "consent": True, "hours_valid": 2}
    assert client.post("/api/sharing", headers=h, json={**body, "consent": False}).status_code == 400
    assert client.post("/api/sharing", headers=h, json=body).status_code == 403          # sharing is off by default
    client.put("/api/profile", headers=h, json={"allow_sharing": True})
    share = client.post("/api/sharing", headers=h, json=body)
    assert share.status_code == 201
    token, share_id = share.json()["token"], share.json()["id"]
    client.put(f"/api/ai/summaries/{sid}", headers=h, json={"content": "## Edited\n- shared text"})
    viewed = client.get(f"/api/sharing/{token}")                                          # no login needed
    assert viewed.status_code == 200 and "shared text" in viewed.json()["content"]
    assert len(client.get("/api/sharing", headers=h).json()) == 1
    other = register(client, "b@example.com")
    assert client.get("/api/sharing", headers=other).json() == []
    assert client.delete(f"/api/sharing/{share_id}", headers=other).status_code == 404
    db = next(app.dependency_overrides[get_db]())
    perm = db.query(SharingPermission).filter_by(token=token).one()
    perm.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    assert client.get(f"/api/sharing/{token}").status_code == 410
    perm.expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    db.commit()
    assert client.delete(f"/api/sharing/{share_id}", headers=h).status_code == 204
    assert client.get(f"/api/sharing/{token}").status_code == 404
