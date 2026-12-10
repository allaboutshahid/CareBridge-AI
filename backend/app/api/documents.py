import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import HealthTimeline, MedicalDocument, User
from app.schemas import Category, DocumentDetail, DocumentOut
from app.utils.files import delete_stored_file, upload_path, validate_upload

router = APIRouter(prefix="/documents", tags=["documents"])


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
    return owned_or_404(db, MedicalDocument, doc_id, user)


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = owned_or_404(db, MedicalDocument, doc_id, user)
    delete_stored_file(doc.stored_name)
    db.delete(doc)
    db.commit()
