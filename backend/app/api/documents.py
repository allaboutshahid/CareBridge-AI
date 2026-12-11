import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import ExtractedRecord, HealthTimeline, MedicalDocument, User
from app.schemas import Category, DocumentDetail, DocumentOut
from app.services.extraction import ExtractionError, extract
from app.services.parsing import detect_doc_type, find_dates, parse_records
from app.utils.files import delete_stored_file, upload_path, validate_upload

router = APIRouter(prefix="/documents", tags=["documents"])
PAGE_SEP = "\f"  # extracted_text stores one string; pages are separated by a form feed


def process_document(db: Session, doc: MedicalDocument) -> None:
    """Extract text and structured values. Never logs document content."""
    db.query(ExtractedRecord).filter(ExtractedRecord.document_id == doc.id).delete()
    path = str(upload_path() / Path(doc.stored_name).name)
    try:
        result = extract(path, doc.content_type)
    except ExtractionError as e:
        doc.status, doc.status_note, doc.extracted_text, doc.doc_type = "failed", str(e)[:255], None, None
        return
    except Exception:
        doc.status, doc.status_note, doc.extracted_text, doc.doc_type = "failed", "This file could not be read", None, None
        return
    text = PAGE_SEP.join(result.pages)
    if not text.strip():
        doc.status, doc.extracted_text, doc.doc_type = "failed", None, None
        doc.status_note = result.note or "No readable text was found in this file"
        return
    doc.extracted_text = text
    doc.doc_type = detect_doc_type(text)
    doc.status, doc.status_note = "processed", result.note
    for r in parse_records(result.pages):
        db.add(ExtractedRecord(user_id=doc.user_id, document_id=doc.id, **r))


def _detail(db: Session, doc: MedicalDocument) -> DocumentDetail:
    records = db.scalars(select(ExtractedRecord).where(ExtractedRecord.document_id == doc.id)
                         .order_by(ExtractedRecord.page, ExtractedRecord.created_at)).all()
    text = doc.extracted_text or ""
    base = DocumentOut.model_validate(doc).model_dump()
    return DocumentDetail(**base, extracted_text=doc.extracted_text, pages=text.split(PAGE_SEP) if text else [],
                          dates=find_dates(text), records=records)


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload(file: UploadFile = File(...), category: Category = Form("other"),
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = await file.read()
    try:
        ext, content_type = validate_upload(file.filename or "", data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    stored = f"{uuid.uuid4().hex}{ext}"  # random name: user input never becomes a path
    (upload_path() / stored).write_bytes(data)
    doc = MedicalDocument(user_id=user.id, filename=(file.filename or "document")[:255], stored_name=stored,
                          content_type=content_type, size_bytes=len(data), category=category)
    db.add(doc)
    db.flush()
    process_document(db, doc)
    db.add(HealthTimeline(user_id=user.id, event_type="report", category=category, title=f"Uploaded {doc.filename}",
                          event_date=datetime.now(timezone.utc), document_id=doc.id))
    db.commit()
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(category: Category | None = None, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    q = select(MedicalDocument).where(MedicalDocument.user_id == user.id).order_by(MedicalDocument.created_at.desc())
    if category:
        q = q.where(MedicalDocument.category == category)
    return db.scalars(q).all()


@router.get("/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _detail(db, owned_or_404(db, MedicalDocument, doc_id, user))


@router.post("/{doc_id}/reprocess", response_model=DocumentDetail)
def reprocess(doc_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = owned_or_404(db, MedicalDocument, doc_id, user)
    process_document(db, doc)
    db.commit()
    return _detail(db, doc)


@router.get("/{doc_id}/file")
def original_file(doc_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = owned_or_404(db, MedicalDocument, doc_id, user)
    path = upload_path() / Path(doc.stored_name).name
    if not path.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(path, media_type=doc.content_type, filename=doc.filename, content_disposition_type="inline")


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = owned_or_404(db, MedicalDocument, doc_id, user)
    delete_stored_file(doc.stored_name)
    db.delete(doc)
    db.commit()
