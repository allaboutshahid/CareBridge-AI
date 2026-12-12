import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import glossary, llm
from app.ai.prompts import RULES, language_line
from app.ai.retrieval import Chunk, build_chunks, search
from app.ai.validation import SAFE_FALLBACK, AIValidationError, validate_output
from app.models import ExtractedRecord, MedicalDocument, User

NOT_FOUND = "I couldn't find that in your uploaded documents."


@dataclass
class Answer:
    text: str
    sources: list[dict] = field(default_factory=list)
    is_demo: bool = True


def load_docs(db: Session, user: User, document_ids) -> list[MedicalDocument]:
    """Only documents owned by `user`. Ids that belong to someone else are silently ignored."""
    q = select(MedicalDocument).where(MedicalDocument.user_id == user.id, MedicalDocument.status == "processed",
                                      MedicalDocument.extracted_text.isnot(None))
    if document_ids:
        q = q.where(MedicalDocument.id.in_(document_ids))
    return list(db.scalars(q.order_by(MedicalDocument.created_at)))


def detect_intent(message: str) -> str:
    low = message.lower()
    if re.search(r"\bcompar", low):
        return "compare"
    if re.search(r"\bwhich tests|\btests? (?:are )?mentioned|\blist (?:of )?(?:the )?tests|\bwhat tests", low):
        return "tests"
    if re.search(r"\bsummar", low):
        return "summary"
    return "search"


def _records_table(db: Session, user: User, docs, compare: bool) -> list[str]:
    ids = [d.id for d in docs]
    recs = list(db.scalars(select(ExtractedRecord).where(ExtractedRecord.user_id == user.id,
                                                          ExtractedRecord.document_id.in_(ids))))
    names = {d.id: d.filename for d in docs}
    by_test: dict[str, list[str]] = {}
    for r in recs:
        unit = f" {r.unit}" if r.unit else ""
        by_test.setdefault(r.test_name, []).append(f"{names[r.document_id]}: {r.value}{unit}")
    if compare:
        by_test = {k: v for k, v in by_test.items() if len(v) > 1}
    return [f"- {t}: " + "; ".join(v) for t, v in by_test.items()]


def _sources(chunks: list[Chunk]) -> list[dict]:
    return [{"n": i, "document_id": c.document_id, "filename": c.filename, "page": c.page,
             "excerpt": c.text[:300]} for i, c in enumerate(chunks, start=1)]


def answer(db: Session, user: User, message: str, language: str, document_ids) -> Answer:
    docs = load_docs(db, user, document_ids)
    if not docs:
        return Answer("You don't have any readable documents yet. Upload a report first.")
    intent = detect_intent(message)
    chunks = build_chunks(docs)
    if intent == "summary":
        seen, hits = set(), []
        for c in chunks:
            if c.document_id not in seen:
                seen.add(c.document_id)
                hits.append(c)
        hits = hits[:6]
    elif intent in ("tests", "compare"):
        hits = []
    else:
        hits = search(message, chunks)
    table = _records_table(db, user, docs, compare=True) if intent == "compare" else (
        _records_table(db, user, docs, compare=False) if intent == "tests" else [])
    terms = glossary.lookup(message)
    sources = _sources(hits)

    if not hits and not table and not terms:
        return Answer(NOT_FOUND + " Try rephrasing, or check that the report has been read on its page.", [], llm.is_demo())

    if not llm.is_demo():
        passages = "\n".join(f"<DOCUMENT id=\"S{s['n']}\" name=\"{s['filename']}\" page=\"{s['page']}\">\n{hits[s['n']-1].text}\n</DOCUMENT>"
                             for s in sources)
        facts = ("\nValues table:\n" + "\n".join(table)) if table else ""
        user_msg = f"{language_line(language)}\nQuestion: {message}\n{passages}{facts}"
        try:
            text = validate_output(llm.complete(RULES, user_msg))
            return Answer(text, sources, is_demo=False)
        except AIValidationError:
            return Answer(SAFE_FALLBACK, sources, is_demo=False)
        except llm.LLMError:
            pass  # fall through to the demo answer

    lines = ["DEMO response (no AI key is configured, so I'm quoting your documents directly)."]
    if language != "en":
        lines.append("Hindi and Assamese answers need an AI key. Showing English for now.")
    if table:
        lines += ["", "From your documents:"] + table
    if sources:
        lines += ["", "Most relevant passages:"]
        lines += [f"[S{s['n']}] {s['filename']}, page {s['page']}: {s['excerpt']}" for s in sources]
    if terms:
        lines += ["", "General information (not from your documents):"]
        lines += [f"- {name}: {meaning}" for name, meaning in terms]
    lines += ["", "I can only repeat what your documents say. Please discuss your results with your doctor."]
    return Answer("\n".join(lines), sources, True)
