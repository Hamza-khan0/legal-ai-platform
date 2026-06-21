from dataclasses import dataclass
from hashlib import sha256
from pathlib import PurePath
import re
import unicodedata

from fastapi import HTTPException, UploadFile, status


ALLOWED_EXTENSIONS: dict[str, set[str]] = {
    "pdf": {"application/pdf"},
    "doc": {"application/msword"},
    "docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "txt": {"text/plain"},
    "rtf": {"application/rtf", "text/rtf"},
    "png": {"image/png"},
    "jpg": {"image/jpeg"},
    "jpeg": {"image/jpeg"},
    "tiff": {"image/tiff"},
}

BLOCKED_INNER_EXTENSIONS = {
    "bat",
    "cmd",
    "com",
    "dll",
    "exe",
    "hta",
    "html",
    "js",
    "jar",
    "msi",
    "ps1",
    "scr",
    "sh",
    "vbs",
    "zip",
    "rar",
    "7z",
    "gz",
    "tar",
}

CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class ValidatedUpload:
    original_filename: str
    stored_filename: str
    mime_type: str
    file_extension: str
    size_bytes: int
    checksum_sha256: str
    content: bytes


def sanitize_filename(filename: str) -> str:
    name = PurePath(filename.replace("\\", "/")).name
    normalized = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "-", normalized).strip(".-_")
    return normalized or "document"


def _extension_parts(filename: str) -> list[str]:
    return [part.lower() for part in sanitize_filename(filename).split(".") if part]


def _detect_signature(content: bytes) -> str | None:
    sample = content[:512]
    if sample.startswith(b"%PDF-"):
        return "pdf"
    if sample.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if sample.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if sample.startswith((b"II*\x00", b"MM\x00*")):
        return "tiff"
    if sample.startswith(b"{\\rtf"):
        return "rtf"
    if sample.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "doc"
    if sample.startswith(b"PK\x03\x04") and b"word/" in content[:4096]:
        return "docx"
    try:
        content[:4096].decode("utf-8")
        return "txt"
    except UnicodeDecodeError:
        return None


async def validate_upload_file(
    *,
    upload: UploadFile,
    max_size_bytes: int,
) -> ValidatedUpload:
    original_filename = upload.filename or "document"
    safe_name = sanitize_filename(original_filename)
    parts = _extension_parts(safe_name)
    if len(parts) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File extension is required")
    extension = parts[-1]
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type")
    if any(part in BLOCKED_INNER_EXTENSIONS for part in parts[:-1]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deceptive or executable filename extensions are not allowed",
        )

    content = bytearray()
    while True:
        chunk = await upload.read(CHUNK_SIZE)
        if not chunk:
            break
        content.extend(chunk)
        if len(content) > max_size_bytes:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File is too large")

    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    declared_type = (upload.content_type or "").split(";")[0].lower()
    if declared_type not in ALLOWED_EXTENSIONS[extension]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content type does not match the extension allowlist",
        )

    detected_extension = _detect_signature(bytes(content))
    if detected_extension is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File signature is not supported")
    if detected_extension == "jpg" and extension == "jpeg":
        detected_extension = "jpeg"
    if detected_extension != extension:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File signature does not match the extension",
        )

    return ValidatedUpload(
        original_filename=original_filename,
        stored_filename=safe_name,
        mime_type=declared_type,
        file_extension=extension,
        size_bytes=len(content),
        checksum_sha256=sha256(content).hexdigest(),
        content=bytes(content),
    )
