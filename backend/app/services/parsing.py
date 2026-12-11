"""Rule-based structured extraction. Only reports what is literally in the text; never fills gaps."""
import re

_NUM = r"\d+(?:\.\d+)?"
_LINE = re.compile(
    rf"^(?P<name>[A-Za-z][A-Za-z0-9 ()/%.\-]{{1,60}}?)\s+(?P<value>{_NUM})\s*"
    rf"(?P<unit>[A-Za-zµ%/][A-Za-zµ%/0-9^*.]*)?\s*\(?(?P<ref>{_NUM}\s*[-–]\s*{_NUM})?\)?\s*$"
)
_SKIP_PREFIXES = ("page", "date", "report", "age", "phone", "tel", "patient", "id", "sample", "ref")

DOC_TYPES = [
    ("Complete Blood Count", ("complete blood count", "cbc", "hemoglobin", "haemoglobin")),
    ("Lipid Profile", ("lipid", "cholesterol", "triglyceride")),
    ("Liver Function Test", ("liver function", "sgpt", "sgot", "bilirubin")),
    ("Kidney Function Test", ("kidney function", "creatinine", "blood urea")),
    ("Thyroid Profile", ("thyroid", "tsh")),
    ("Blood Glucose", ("hba1c", "glucose")),
    ("Imaging Report", ("x-ray", "ultrasound", "mri", "ct scan")),
    ("Prescription", ("prescription", "rx ", "tab.", "capsule")),
]

_DATE_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
    r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?,?\s+\d{4}\b",
]


def detect_doc_type(text: str) -> str | None:
    """A possible type based on keywords, or None when nothing matches."""
    low = text.lower()
    for name, words in DOC_TYPES:
        if any(w in low for w in words):
            return name
    return None


def find_dates(text: str) -> list[str]:
    """Dates exactly as written in the document, in order of appearance."""
    found: list[tuple[int, str]] = []
    for pattern in _DATE_PATTERNS:
        found += [(m.start(), m.group()) for m in re.finditer(pattern, text)]
    seen, out = set(), []
    for _, d in sorted(found):
        if d not in seen:
            seen.add(d)
            out.append(d)
    return out


def _clean_ref(ref: str | None) -> str | None:
    return re.sub(r"\s*[-–]\s*", "-", ref) if ref else None


def parse_records(pages: list[str]) -> list[dict]:
    records = []
    for page_no, text in enumerate(pages, start=1):
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if "|" in line:
                parts = [p.strip() for p in line.split("|")]
                if len(parts) >= 2 and re.fullmatch(_NUM, parts[1]) and parts[0]:
                    records.append({"test_name": parts[0][:200], "value": parts[1],
                                    "unit": (parts[2] or None) if len(parts) > 2 else None,
                                    "reference_range": _clean_ref(parts[3]) if len(parts) > 3 else None,
                                    "page": page_no})
                continue
            m = _LINE.match(line)
            if not m or m["name"].lower().startswith(_SKIP_PREFIXES):
                continue
            if not (m["unit"] or m["ref"]):   # a bare "Name 12" is too ambiguous to trust
                continue
            records.append({"test_name": m["name"].strip(), "value": m["value"], "unit": m["unit"],
                            "reference_range": _clean_ref(m["ref"]), "page": page_no})
    return records
