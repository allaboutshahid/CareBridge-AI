from pathlib import Path

from app.core.config import settings

ALLOWED = {
    ".pdf": ("application/pdf", b"%PDF"),
    ".png": ("image/png", b"\x89PNG"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}


def upload_path() -> Path:
    p = Path(settings.upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


def validate_upload(filename: str, data: bytes) -> tuple[str, str]:
    """Return (extension, content_type) or raise ValueError. Checks extension, size and magic bytes."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED:
        raise ValueError("Only PDF, PNG, JPG and JPEG files are allowed")
    if len(data) == 0:
        raise ValueError("File is empty")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise ValueError(f"File exceeds {settings.max_upload_mb} MB limit")
    content_type, magic = ALLOWED[ext]
    if not data.startswith(magic):
        raise ValueError("File content does not match its extension")
    return ext, content_type


def delete_stored_file(stored_name: str) -> None:
    (upload_path() / Path(stored_name).name).unlink(missing_ok=True)
