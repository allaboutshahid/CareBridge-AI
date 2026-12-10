"""Create a synthetic demo account. Run from the project root:  python database/seed.py
All data is SYNTHETIC and for demonstration only."""
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
os.chdir(BACKEND)
sys.path.insert(0, str(BACKEND))

import fitz  # PyMuPDF

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (Appointment, EmergencyInformation, ExtractedRecord, HealthTimeline, MedicalDocument,
                        PatientProfile, User)
from app.utils.files import upload_path

EMAIL, PASSWORD = "demo@carebridge.ai", "DemoPass123"

REPORTS = [
    ("cbc_report_march.pdf", datetime(2026, 3, 12, tzinfo=timezone.utc), [
        ("Hemoglobin", "12.8", "g/dL", "13.0-17.0"), ("WBC Count", "6800", "cells/uL", "4000-11000"),
        ("Platelet Count", "245000", "cells/uL", "150000-410000")]),
    ("cbc_report_september.pdf", datetime(2026, 9, 5, tzinfo=timezone.utc), [
        ("Hemoglobin", "13.6", "g/dL", "13.0-17.0"), ("WBC Count", "7100", "cells/uL", "4000-11000"),
        ("Platelet Count", "260000", "cells/uL", "150000-410000")]),
]


def make_pdf(path: Path, title: str, date: datetime, rows) -> str:
    lines = [f"SYNTHETIC DEMO REPORT - {title}", f"Report date: {date:%Y-%m-%d}", "Test | Result | Unit | Reference range"]
    lines += [" | ".join(r) for r in rows]
    text = "\n".join(lines)
    doc = fitz.open()
    doc.new_page().insert_text((50, 72), text, fontsize=11)
    doc.save(str(path))
    doc.close()
    return text


def main() -> None:
    db = SessionLocal()
    if db.scalar(select(User).where(User.email == EMAIL)):
        print("Demo user already exists:", EMAIL)
        return
    user = User(email=EMAIL, password_hash=hash_password(PASSWORD), full_name="Demo Patient", language="en")
    db.add(user)
    db.flush()
    db.add(PatientProfile(user_id=user.id, date_of_birth="2003-06-15"))
    db.add(EmergencyInformation(user_id=user.id, contact_name="Demo Contact", contact_phone="+91 00000 00000",
                                allergies="Synthetic example entry", notes="Demo data only"))
    for filename, date, rows in REPORTS:
        stored = f"{uuid.uuid4().hex}.pdf"
        path = upload_path() / stored
        text = make_pdf(path, "Complete Blood Count", date, rows)
        doc = MedicalDocument(user_id=user.id, filename=filename, stored_name=stored, content_type="application/pdf",
                              size_bytes=path.stat().st_size, category="lab_report", status="processed",
                              doc_type="Complete Blood Count", extracted_text=text)
        db.add(doc)
        db.flush()
        for name, value, unit, ref in rows:
            db.add(ExtractedRecord(user_id=user.id, document_id=doc.id, test_name=name, value=value,
                                   unit=unit, reference_range=ref, page=1))
        db.add(HealthTimeline(user_id=user.id, event_type="report", category="lab_report",
                              title=f"Uploaded {filename}", event_date=date, document_id=doc.id))
    now = datetime.now(timezone.utc)
    db.add(Appointment(user_id=user.id, doctor_name="Dr. Demo Sharma", clinic="Demo City Clinic",
                       scheduled_at=now + timedelta(days=7), notes="Bring recent reports"))
    db.add(HealthTimeline(user_id=user.id, event_type="consultation", title="General check-up (demo)",
                          description="Synthetic example entry", event_date=now - timedelta(days=30)))
    db.commit()
    print(f"Demo user created: {EMAIL} / {PASSWORD}")


if __name__ == "__main__":
    main()
