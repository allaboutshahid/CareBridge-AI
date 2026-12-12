import pytest

from app.ai import llm
from app.ai.validation import AIValidationError, validate_output
from app.core.config import settings
from tests.conftest import register
from tests.test_extraction import REPORT, make_pdf


def upload(client, h, name="cbc.pdf", lines=REPORT):
    r = client.post("/api/documents/upload", headers=h, files={"file": (name, make_pdf(lines), "application/pdf")})
    assert r.status_code == 201
    return r.json()


def test_explain_report_demo_mode(client):
    h = register(client)
    doc = upload(client, h)
    r = client.post("/api/ai/explain-report", headers=h, json={"document_id": doc["id"]})
    assert r.status_code == 200
    body = r.json()
    assert body["is_demo"] is True and body["content"].startswith("DEMO")
    assert "does not diagnose" in body["disclaimer"]
    hb = next(v for v in body["values"] if v["test_name"] == "Hemoglobin")
    assert hb["position"] == "within printed range"
    assert any(t["term"] == "Hemoglobin" for t in body["terms"])
    other = register(client, "b@example.com")
    assert client.post("/api/ai/explain-report", headers=other, json={"document_id": doc["id"]}).status_code == 404


def test_chat_is_grounded_and_cites_sources(client):
    h = register(client)
    doc = upload(client, h)
    r = client.post("/api/ai/chat", headers=h, json={"message": "What is my hemoglobin value?"}).json()
    assert r["is_demo"] is True and r["sources"] and r["sources"][0]["filename"] == "cbc.pdf"
    assert r["sources"][0]["document_id"] == doc["id"] and r["sources"][0]["page"] == 1
    assert "13.6" in r["answer"]
    follow = client.post("/api/ai/chat", headers=h, json={"message": "tests mentioned", "session_id": r["session_id"]}).json()
    assert follow["session_id"] == r["session_id"] and "Hemoglobin" in follow["answer"]


def test_chat_says_when_documents_do_not_contain_the_answer(client):
    h = register(client)
    upload(client, h)
    r = client.post("/api/ai/chat", headers=h, json={"message": "What is my vitamin D cholesterol zebra level?"}).json()
    assert "General information" in r["answer"] or "couldn't find" in r["answer"]
    r2 = client.post("/api/ai/chat", headers=h, json={"message": "xylophone quasar"}).json()
    assert "couldn't find" in r2["answer"] and r2["sources"] == []


def test_chat_cannot_reach_another_users_documents(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com")
    doc = upload(client, a, lines=["Secret Marker 999 mg/dL 1-2"])
    r = client.post("/api/ai/chat", headers=b, json={"message": "secret marker"}).json()
    assert r["sources"] == [] and "999" not in r["answer"]
    r = client.post("/api/ai/chat", headers=b, json={"message": "secret marker", "document_ids": [doc["id"]]}).json()
    assert r["sources"] == [] and "999" not in r["answer"]
    sid = client.post("/api/ai/chat", headers=a, json={"message": "secret marker"}).json()["session_id"]
    assert client.post("/api/ai/chat", headers=b, json={"message": "hi", "session_id": sid}).status_code == 404


def test_compare_reports(client):
    h = register(client)
    upload(client, h, "march.pdf", ["Hemoglobin | 12.8 | g/dL | 13.0-17.0"])
    upload(client, h, "sept.pdf", ["Hemoglobin | 13.6 | g/dL | 13.0-17.0"])
    r = client.post("/api/ai/chat", headers=h, json={"message": "Compare these two reports"}).json()
    assert "march.pdf: 12.8" in r["answer"] and "sept.pdf: 13.6" in r["answer"]


def test_output_validation_blocks_medical_advice():
    for bad in ["You should stop taking your tablets.", "You have diabetes.", "Increase your dose to 20 mg."]:
        with pytest.raises(AIValidationError):
            validate_output(bad)
    assert validate_output("Your report lists hemoglobin as 13.6 g/dL [S1].").startswith("Your report")


def test_real_mode_uses_llm_with_rules_and_validates(client, monkeypatch):
    h = register(client)
    upload(client, h)
    settings.llm_api_key = "test-key"
    seen = {}

    def fake(system, user, max_tokens=900):
        seen["system"], seen["user"] = system, user
        return "Your hemoglobin is listed as 13.6 g/dL [S1]."

    monkeypatch.setattr(llm, "complete", fake)
    r = client.post("/api/ai/chat", headers=h, json={"message": "hemoglobin value", "language": "hi"}).json()
    assert r["is_demo"] is False and "13.6" in r["answer"]
    assert "Never diagnose" in seen["system"] and "<DOCUMENT" in seen["user"] and "Hindi" in seen["user"]

    monkeypatch.setattr(llm, "complete", lambda *a, **k: "You should stop taking your medicine.")
    r = client.post("/api/ai/chat", headers=h, json={"message": "hemoglobin value"}).json()
    assert "can't give a medical opinion" in r["answer"]

    def broken(*a, **k):
        raise llm.LLMError("down")

    monkeypatch.setattr(llm, "complete", broken)
    r = client.post("/api/ai/chat", headers=h, json={"message": "hemoglobin value"}).json()
    assert r["is_demo"] is True and "13.6" in r["answer"]


def test_translate_demo_mode(client):
    h = register(client)
    r = client.post("/api/ai/translate", headers=h, json={"text": "Hemoglobin", "target_language": "hi"}).json()
    assert r["is_demo"] is True and "Hemoglobin" in r["text"]
