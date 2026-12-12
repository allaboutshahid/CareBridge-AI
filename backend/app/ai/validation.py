"""Checks run on every AI answer before it is shown or saved."""
import re

MAX_LEN = 4000
_PROHIBITED = [
    r"\byou (?:definitely |probably |likely )?(?:have|are suffering from) [a-z ]{0,40}(?:disease|cancer|diabetes|anemia|anaemia|infection|disorder|deficiency)\b",
    r"\byou should (?:take|stop|start|increase|decrease|skip)\b",
    r"\b(?:increase|decrease|stop|start|double|halve) (?:your|the) (?:dose|dosage|medication|medicine|tablets?)\b",
    r"\bthis (?:report )?(?:proves|confirms) (?:that )?you\b",
    r"\bi (?:hereby )?diagnose\b",
]
SAFE_FALLBACK = ("I can't give a medical opinion. I can only point to what your documents say. "
                 "Please discuss your results with your doctor.")


class AIValidationError(Exception):
    pass


def validate_output(text: str) -> str:
    text = (text or "").strip()
    if not text:
        raise AIValidationError("empty answer")
    if len(text) > MAX_LEN:
        text = text[:MAX_LEN].rstrip() + "..."
    low = text.lower()
    for pattern in _PROHIBITED:
        if re.search(pattern, low):
            raise AIValidationError("answer contained diagnostic or treatment advice")
    return text
