from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import chat as chat_ai
from app.ai import explain as explain_ai
from app.ai import llm
from app.ai.prompts import LANGUAGE_NAMES, RULES
from app.ai.validation import AIValidationError, validate_output
from app.core.database import get_db
from app.core.deps import get_current_user, owned_or_404
from app.models import AISummary, ChatMessage, ChatSession, ExtractedRecord, MedicalDocument, User
from app.schemas import ChatIn, ChatOut, ExplainIn, ExplainOut, TranslateIn, TranslateOut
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
