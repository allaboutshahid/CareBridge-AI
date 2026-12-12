"""VisitReady AI: a consultation-preparation summary built only from the user's own documents."""
import re
from datetime import date

from app.ai import llm
from app.ai.prompts import RULES, language_line
from app.ai.validation import AIValidationError, validate_output
from app.ai.explain import DISCLAIMER, _position
from app.services.parsing import find_dates

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
FOLLOW_UP = re.compile(r"follow[- ]?up|review after|repeat (?:the )?test|next (?:visit|appointment)|come back|re-?check", re.I)


def parse_date(s: str) -> date | None:
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    try:
        if m:
            return date(int(m[1]), int(m[2]), int(m[3]))
        m = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?,?\s+(\d{4})", s)
        if m and m[2].lower() in MONTHS:
            return date(int(m[3]), MONTHS[m[2].lower()], int(m[1]))
    except ValueError:
        pass
    return None  # other formats such as 03/04/2026 are ambiguous (day/month), so they are never guessed


def doc_date(doc) -> date | None:
    for s in find_dates(doc.extracted_text or ""):
        d = parse_date(s)
        if d:
            return d
    return None


def order_docs(docs):
    """Dated documents first, oldest to newest; undated ones follow in upload order."""
    return sorted(docs, key=lambda d: (doc_date(d) is None, doc_date(d) or date.max, d.created_at))


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def build_summary(docs, records_by_doc: dict, all_docs_status: list | None = None) -> str:
    docs = order_docs(docs)
    names = {d.id: d.filename for d in docs}
    out = ["## Overview of your documents"]
    for d in docs:
        dt = doc_date(d)
        out.append(f"- {d.filename}: {d.category.replace('_', ' ')}; possible type: {d.doc_type or 'not identified'}; "
                   f"date in document: {dt.isoformat() if dt else 'not stated'}")

    out += ["", "## Information in date order"]
    for d in docs:
        dt = doc_date(d)
        out.append(f"- {dt.isoformat() if dt else 'Date not stated'}: {d.filename} "
                   f"({len(records_by_doc.get(d.id, []))} values listed)")

    out += ["", "## Reported values"]
    any_values = False
    for d in docs:
        for r in records_by_doc.get(d.id, []):
            any_values = True
            unit = f" {r.unit}" if r.unit else ""
            ref = f"printed range {r.reference_range}" if r.reference_range else "reference range not stated"
            out.append(f"- {r.test_name}: {r.value}{unit} ({ref}; {_position(r.value, r.reference_range)}) - {names[d.id]}")
    if not any_values:
        out.append("- No test values could be read from the selected documents.")

    out += ["", "## Comparing reports"]
    by_test: dict[str, list] = {}
    for d in docs:
        for r in records_by_doc.get(d.id, []):
            by_test.setdefault(r.test_name, []).append((d, r))
    comparisons = []
    for test, rows in by_test.items():
        if len(rows) < 2:
            continue
        parts = [f"{r.value}{(' ' + r.unit) if r.unit else ''} ({names[d.id]})" for d, r in rows]
        line = f"- {test}: " + " -> ".join(parts)
        first, last = rows[0][1], rows[-1][1]
        a, b = _num(first.value), _num(last.value)
        if a is not None and b is not None and first.unit == last.unit:
            line += f". Difference between first and last: {b - a:+.2f}{(' ' + last.unit) if last.unit else ''}"
        comparisons.append((test, rows, line))
    out += [c[2] for c in comparisons] or ["- Only one report lists each test, so there is nothing to compare yet."]

    out += ["", "## Follow-up mentioned in the documents"]
    found = False
    for d in docs:
        for page_no, page in enumerate((d.extracted_text or "").split("\f"), start=1):
            for line in page.splitlines():
                if FOLLOW_UP.search(line):
                    found = True
                    out.append(f"- \"{line.strip()[:200]}\" ({d.filename}, page {page_no})")
    if not found:
        out.append("- No follow-up instructions were found in the selected documents.")

    out += ["", "## Questions you may want to ask your doctor"]
    for d in docs:
        for r in records_by_doc.get(d.id, []):
            pos = _position(r.value, r.reference_range)
            if pos in ("below printed range", "above printed range"):
                unit = f" {r.unit}" if r.unit else ""
                out.append(f"- My {r.test_name} is listed as {r.value}{unit}, {pos} ({r.reference_range}) in {names[d.id]}. What does this mean for me?")
    for test, rows, _ in comparisons[:3]:
        out.append(f"- My {test} changed from {rows[0][1].value} to {rows[-1][1].value} between reports. Is that expected?")
    out += ["- Do any of these tests need to be repeated, and when?",
            "- Is there anything in these reports you would like me to monitor before my next visit?",
            "- Are there other tests or documents I should bring next time?"]

    out += ["", "## Missing or unclear information"]
    missing = []
    for d in docs:
        recs = records_by_doc.get(d.id, [])
        if not recs:
            missing.append(f"- {d.filename}: no test values could be read.")
        for r in recs:
            if not r.reference_range:
                missing.append(f"- {r.test_name} in {d.filename}: reference range not stated.")
            if not r.unit:
                missing.append(f"- {r.test_name} in {d.filename}: unit not stated.")
        if doc_date(d) is None:
            missing.append(f"- {d.filename}: no clear date found, so its place in the timeline is uncertain.")
        if d.status_note:
            missing.append(f"- {d.filename}: {d.status_note}")
    out += missing or ["- Nothing obviously missing was detected. Please still check the originals."]

    out += ["", "## Important", f"- {DISCLAIMER}", "- This summary only repeats what your documents say. It does not interpret results or suggest treatment."]
    return "\n".join(out)


def generate(docs, records_by_doc, language: str) -> tuple[str, bool]:
    base = build_summary(docs, records_by_doc)
    if language != "en" or not llm.is_demo():
        if not llm.is_demo():
            user = (f"{language_line(language)}\nRewrite this consultation-preparation summary in plain language. Keep the "
                    "same section headings (lines starting with '## ') and every value, date and file name exactly as given. "
                    "Do not add facts.\n<DOCUMENT id=\"S1\" name=\"summary\">\n" + base + "\n</DOCUMENT>")
            try:
                return validate_output(llm.complete(RULES, user, max_tokens=1800)), False
            except (llm.LLMError, AIValidationError):
                pass
        if language != "en":
            base = "Hindi and Assamese summaries need an AI key. Showing English for now.\n\n" + base
    return base, True
