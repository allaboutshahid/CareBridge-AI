import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import chat as chat_ai
from app.ai import explain as explain_ai
from app.ai import llm
from app.ai import visit_ready as visit_ai
from app.ai.prompts import LANGUAGE_NAMES, RULES
from app.ai.validation import AIValidationError, validate_output
from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import AISummary, ChatMessage, ChatSession, ExtractedRecord, MedicalDocument, User
from app.schemas import (ChatIn, ChatOut, ExplainIn, ExplainOut, SummaryOut, SummaryUpdate, TranslateIn, TranslateOut,
                         VisitReadyIn)
from app.utils.pdf import latin_only, summary_pdf
from app.utils.ratelimit import rate_limit

router = APIRouter(prefix="/ai", tags=["ai"], dependencies=[Depends(rate_limit(30, 60))])


@router.post("/explain-report", response_model=ExplainOut)
def explain_report(body: ExplainIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = owned_or_404(db, MedicalDocument, body.document_id, user)
    records = list(db.scalars(select(ExtractedRecord).where(ExtractedRecord.document_id == doc.id)
                              .order_by(ExtractedRecord.page, ExtractedRecord.created_at)))
    if doc.status != "processed" or not doc.extracted_text:
        return ExplainOut(summary_id="00000000-0000-0000-0000-000000000000", content="This document has not been read yet, "
                          "so there is nothing to explain. Open it and click 'Read again'.", is_demo=True, values=[], terms=[],
                          disclaimer=explain_ai.DISCLAIMER)
    content, is_demo, values, terms = explain_ai.explain(doc, records, body.language)
    summary = AISummary(user_id=user.id, kind="explain", content=content, document_ids=[str(doc.id)], is_demo=is_demo)
    db.add(summary)
    db.commit()
    return ExplainOut(summary_id=summary.id, content=content, is_demo=is_demo, values=values,
                      terms=[{"term": t, "meaning": m} for t, m in terms], disclaimer=explain_ai.DISCLAIMER)


@router.post("/chat", response_model=ChatOut)
def chat(body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.session_id:
        session = owned_or_404(db, ChatSession, body.session_id, user)
    else:
        session = ChatSession(user_id=user.id, title=body.message[:80])
        db.add(session)
        db.flush()
    ans = chat_ai.answer(db, user, body.message, body.language, body.document_ids)
    db.add(ChatMessage(user_id=user.id, session_id=session.id, role="user", content=body.message))
    db.add(ChatMessage(user_id=user.id, session_id=session.id, role="assistant", content=ans.text, sources=ans.sources))
    db.commit()
    return ChatOut(session_id=session.id, answer=ans.text, sources=ans.sources, is_demo=ans.is_demo,
                   disclaimer=explain_ai.DISCLAIMER)


@router.post("/translate", response_model=TranslateOut)
def translate(body: TranslateIn, user: User = Depends(get_current_user)):
    if llm.is_demo():
        return TranslateOut(text=f"DEMO: translation needs an AI key. Original text:\n{body.text}", is_demo=True)
    system = (RULES + "\nTask: translate the text. Keep original medical terms in English in parentheses. "
              "Translate only; add nothing new.")
    try:
        out = validate_output(llm.complete(system, f"Translate into {LANGUAGE_NAMES[body.target_language]}:\n{body.text}"))
        return TranslateOut(text=out, is_demo=False)
    except (llm.LLMError, AIValidationError):
        return TranslateOut(text=f"DEMO: the AI service could not translate this. Original text:\n{body.text}", is_demo=True)


@router.post("/visit-ready", response_model=SummaryOut)
def visit_ready(body: VisitReadyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ids = list(dict.fromkeys(body.document_ids))
    docs = list(db.scalars(select(MedicalDocument).where(MedicalDocument.user_id == user.id, MedicalDocument.id.in_(ids))))
    if len(docs) != len(ids):
        raise HTTPException(404, "Document not found")
    docs = [d for d in docs if d.status == "processed" and d.extracted_text]
    if not docs:
        raise HTTPException(400, "None of the selected documents have been read yet")
    recs: dict = {d.id: [] for d in docs}
    for r in db.scalars(select(ExtractedRecord).where(ExtractedRecord.user_id == user.id,
                                                      ExtractedRecord.document_id.in_([d.id for d in docs]))
                        .order_by(ExtractedRecord.page, ExtractedRecord.created_at)):
        recs[r.document_id].append(r)
    content, is_demo = visit_ai.generate(docs, recs, body.language)
    summary = AISummary(user_id=user.id, kind="visit_ready", content=content, is_demo=is_demo,
                        document_ids=[str(d.id) for d in docs])
    db.add(summary)
    db.commit()
    return summary


@router.get("/summaries", response_model=list[SummaryOut])
def list_summaries(kind: str = "visit_ready", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(AISummary).where(AISummary.user_id == user.id, AISummary.kind == kind)
                      .order_by(AISummary.created_at.desc()).limit(20)).all()


@router.get("/summaries/{summary_id}", response_model=SummaryOut)
def get_summary(summary_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return owned_or_404(db, AISummary, summary_id, user)


@router.put("/summaries/{summary_id}", response_model=SummaryOut)
def update_summary(summary_id: uuid.UUID, body: SummaryUpdate, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    summary = owned_or_404(db, AISummary, summary_id, user)
    summary.content = body.content
    db.commit()
    return summary


@router.get("/summaries/{summary_id}/pdf")
def summary_as_pdf(summary_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    summary = owned_or_404(db, AISummary, summary_id, user)
    if not latin_only(summary.content):
        raise HTTPException(422, "PDF download does not support Hindi or Assamese text yet. Use Print and choose Save as PDF.")
    pdf = summary_pdf("VisitReady summary", summary.content, summary.is_demo,
                      datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="visitready-summary.pdf"'})
