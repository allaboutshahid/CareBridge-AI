"""Text extraction from uploaded PDFs and images. OCR is optional (needs the Tesseract program)."""
import shutil
from dataclasses import dataclass, field

import fitz  # PyMuPDF
from PIL import Image

from app.core.config import settings

MIN_PAGE_CHARS = 20   # fewer characters than this on a PDF page => treat the page as scanned
MAX_PAGES = 50


class ExtractionError(Exception):
    pass


@dataclass
class ExtractionResult:
    pages: list[str] = field(default_factory=list)
    note: str | None = None


def ocr_available() -> bool:
    try:
        import pytesseract
    except ImportError:
        return False
    if settings.tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
        return True
    return shutil.which("tesseract") is not None


def _ocr(img: Image.Image) -> str:
    import pytesseract
    return pytesseract.image_to_string(img).strip()


def extract_pdf(path: str) -> ExtractionResult:
    result = ExtractionResult()
    ocr_ok = ocr_available()
    skipped_scanned = False
    try:
        doc = fitz.open(path)
    except Exception as e:
        raise ExtractionError("This PDF could not be opened") from e
    with doc:
        if doc.page_count > MAX_PAGES:
            raise ExtractionError(f"PDF has more than {MAX_PAGES} pages")
        for page in doc:
            text = page.get_text().strip()
            if len(text) < MIN_PAGE_CHARS:
                if ocr_ok:
                    pix = page.get_pixmap(dpi=200)
                    text = _ocr(Image.frombytes("RGB", (pix.width, pix.height), pix.samples)) or text
                else:
                    skipped_scanned = True
            result.pages.append(text)
    if skipped_scanned:
        result.note = "Some pages look scanned, but OCR (Tesseract) is not installed, so they were not read."
    return result


def extract_image(path: str) -> ExtractionResult:
    if not ocr_available():
        raise ExtractionError("OCR (Tesseract) is not installed, so images cannot be read yet.")
    try:
        with Image.open(path) as img:
            return ExtractionResult(pages=[_ocr(img.convert("RGB"))])
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError("This image could not be read") from e


def extract(path: str, content_type: str) -> ExtractionResult:
    return extract_pdf(path) if content_type == "application/pdf" else extract_image(path)
