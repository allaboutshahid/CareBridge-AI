import re

from app.ai import glossary, llm
from app.ai.prompts import RULES, language_line
from app.ai.validation import AIValidationError, validate_output
from app.services.parsing import find_dates

DISCLAIMER = ("CareBridge AI is an educational and organizational tool. It does not diagnose, prescribe, or replace "
              "professional medical advice. Please discuss your results with your doctor.")


def _position(value: str | None, ref: str | None) -> str:
    """Compare the printed value with the printed range. This is arithmetic, not interpretation."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*", ref or "")
    try:
        v = float(value or "")
    except ValueError:
        return "not compared"
    if not m:
        return "not compared"
    low, high = float(m.group(1)), float(m.group(2))
    return "below printed range" if v < low else "above printed range" if v > high else "within printed range"


def build_values(records) -> list[dict]:
    return [{"test_name": r.test_name, "value": r.value, "unit": r.unit, "reference_range": r.reference_range,
             "position": _position(r.value, r.reference_range)} for r in records]


def demo_explanation(doc, values: list[dict], terms: list[tuple[str, str]], language: str) -> str:
    dates = find_dates(doc.extracted_text or "")
    lines = ["DEMO response (no AI key is configured, so this is a simple rule-based summary).", ""]
    if language != "en":
        lines += ["Hindi and Assamese explanations need an AI key. Showing English for now.", ""]
    lines.append(f"Possible document type (a keyword-based guess): {doc.doc_type or 'not identified'}.")
    lines.append("Dates written in the document: " + (", ".join(dates) if dates else "none found."))
    lines.append("")
    if values:
        lines.append("Values listed in the report:")
        for v in values:
            unit = f" {v['unit']}" if v["unit"] else ""
            ref = (f"printed reference range {v['reference_range']}" if v["reference_range"]
                   else "reference range not stated")
            lines.append(f"- {v['test_name']}: {v['value']}{unit} ({ref}; {v['position']})")
    else:
        lines.append("No test values could be read from this document.")
    if terms:
        lines += ["", "General information (not from your documents):"]
        lines += [f"- {name}: {meaning}" for name, meaning in terms]
    lines += ["", "This summary only repeats what the document says. It cannot tell you what the results mean for your health."]
    return "\n".join(lines)


def explain(doc, records, language: str) -> tuple[str, bool, list[dict], list[tuple[str, str]]]:
    values = build_values(records)
    terms = glossary.lookup(" ".join(v["test_name"] for v in values) + " " + (doc.extracted_text or ""))
    if not llm.is_demo():
        facts = "\n".join(f"- {v['test_name']}: {v['value']} {v['unit'] or ''} (range: {v['reference_range'] or 'not stated'}; "
                          f"{v['position']})" for v in values) or "(no values extracted)"
        user = (f"{language_line(language)}\nExplain this medical report in simple language.\n"
                f"<DOCUMENT id=\"S1\" name=\"{doc.filename}\">\nExtracted values:\n{facts}\n\nText:\n"
                f"{(doc.extracted_text or '')[:6000]}\n</DOCUMENT>")
        try:
            return validate_output(llm.complete(RULES, user)), False, values, terms
        except (llm.LLMError, AIValidationError):
            pass  # fall back to the demo summary below
    return demo_explanation(doc, values, terms, language), True, values, terms
