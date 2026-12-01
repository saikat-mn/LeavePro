from pathlib import Path
import uuid

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import BadRequestError, NotFoundError


ALLOWED_MIME_TYPES: dict[str, tuple[str, ...]] = {
    "application/pdf": (".pdf",),
    "image/jpeg": (".jpg", ".jpeg"),
    "image/png": (".png",),
}


def _detect_magic_mime(content: bytes) -> str | None:
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


async def save_uploaded_attachment(file: UploadFile) -> tuple[str, str, str]:
    """Validate MIME + magic bytes + size, store with random filename, return (stored_name, original_name, mime_type)."""
    settings = get_settings()
    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_MIME_TYPES:
        raise BadRequestError("Unsupported file type. Only PDF, JPG, and PNG files are allowed.")

    data = await file.read()
    if not data:
        raise BadRequestError("Uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise BadRequestError(f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.")

    detected_mime = _detect_magic_mime(data)
    if detected_mime != content_type:
        raise BadRequestError("File content does not match the declared file type.")

    original_name = Path(file.filename or "attachment").name[:200]
    ext = ALLOWED_MIME_TYPES[detected_mime][0]
    stored_name = f"{uuid.uuid4().hex}{ext}"

    target_dir = settings.upload_path
    target_path = (target_dir / stored_name).resolve()
    if target_path.parent != target_dir:
        raise BadRequestError("Invalid upload path.")

    target_path.write_bytes(data)
    return stored_name, original_name, detected_mime


def resolve_attachment_path(stored_name: str) -> Path:
    """Safely resolve a stored attachment path, preventing directory traversal."""
    settings = get_settings()
    clean_name = Path(stored_name).name
    if clean_name != stored_name or ".." in stored_name or "/" in stored_name or "\\" in stored_name:
        raise BadRequestError("Invalid attachment reference.")
    target_dir = settings.upload_path
    candidate = (target_dir / clean_name).resolve()
    if candidate.parent != target_dir or not candidate.is_file():
        raise NotFoundError("Attachment file not found.")
    return candidate
