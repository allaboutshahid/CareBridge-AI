import io

import fitz
from PIL import Image

from app.services import extraction
from app.services.parsing import detect_doc_type, find_dates, parse_records
from tests.conftest import register


def make_pdf(lines: list[str]) -> bytes:
    doc = fitz.open()
    doc.new_page().insert_text((50, 72), "\n".join(lines), fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def make_scanned_pdf() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (200, 100), "white").save(buf, "PNG")
    doc = fitz.open()
    doc.new_page().insert_image(fitz.Rect(50, 50, 250, 150), stream=buf.getvalue())
    data = doc.tobytes()
    doc.close()
    return data


REPORT = ["Report date: 2026-09-05", "Test | Result | Unit | Reference range",
          "Hemoglobin | 13.6 | g/dL | 13.0-17.0", "Platelet Count 260000 cells/uL 150000 - 410000"]


def test_parsing_extracts_only_what_is_present():
    recs = parse_records(["\n".join(REPORT)])
    assert [r["test_name"] for r in recs] == ["Hemoglobin", "Platelet Count"]
    assert recs[0]["value"] == "13.6" and recs[0]["reference_range"] == "13.0-17.0"
    assert recs[1]["reference_range"] == "150000-410000"
    assert parse_records(["Patient looks well. Page 1\nNo values here"]) == []
    assert parse_records(["Hemoglobin 12"]) == []          # ambiguous bare number is not trusted
    assert find_dates("Report date: 2026-09-05 and 12/03/2026") == ["2026-09-05", "12/03/2026"]
    assert detect_doc_type("random text") is None
    assert detect_doc_type("Hemoglobin 13") == "Complete Blood Count"


def test_pdf_upload_extracts_text_and_records(client):
    h = register(client)
    r = client.post("/api/documents/upload", headers=h, data={"category": "lab_report"},
                    files={"file": ("cbc.pdf", make_pdf(REPORT), "application/pdf")})
    assert r.status_code == 201 and r.json()["status"] == "processed"
    detail = client.get(f"/api/documents/{r.json()['id']}", headers=h).json()
    assert detail["doc_type"] == "Complete Blood Count"
    assert detail["dates"] == ["2026-09-05"]
    assert {x["test_name"] for x in detail["records"]} == {"Hemoglobin", "Platelet Count"}
    assert len(detail["pages"]) == 1 and "Hemoglobin" in detail["pages"][0]
    assert client.get(f"/api/documents/{r.json()['id']}/file", headers=h).status_code == 200


def test_scanned_pdf_without_ocr_is_reported_honestly(client, monkeypatch):
    monkeypatch.setattr(extraction, "ocr_available", lambda: False)
    h = register(client)
    r = client.post("/api/documents/upload", headers=h, files={"file": ("scan.pdf", make_scanned_pdf(), "application/pdf")})
    assert r.json()["status"] == "failed" and "OCR" in r.json()["status_note"]


def test_image_without_ocr_fails_cleanly(client, monkeypatch):
    monkeypatch.setattr(extraction, "ocr_available", lambda: False)
    buf = io.BytesIO()
    Image.new("RGB", (50, 50), "white").save(buf, "PNG")
    h = register(client)
    r = client.post("/api/documents/upload", headers=h, files={"file": ("x.png", buf.getvalue(), "image/png")})
    assert r.status_code == 201 and r.json()["status"] == "failed"


def test_other_users_cannot_read_file_or_reprocess(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com")
    doc = client.post("/api/documents/upload", headers=a, files={"file": ("c.pdf", make_pdf(REPORT), "application/pdf")}).json()
    assert client.get(f"/api/documents/{doc['id']}/file", headers=b).status_code == 404
    assert client.post(f"/api/documents/{doc['id']}/reprocess", headers=b).status_code == 404
    assert client.post(f"/api/documents/{doc['id']}/reprocess", headers=a).status_code == 200
