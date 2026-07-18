from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4
import re

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALLOWED_MIME_TYPES = {
    "text/plain",
    "text/csv",
    "text/markdown",
    "text/html",
    "application/json",
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/gif",
    "application/octet-stream",
}

ALLOWED_EXTENSIONS = {
    ".log",
    ".txt",
    ".json",
    ".csv",
    ".md",
    ".markdown",
    ".html",
    ".htm",
    ".pdf",
    ".docx",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
}


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload: dict[str, Any] = {"sub": subject, "exp": expire}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any] | None:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None


def sanitize_filename(name: str) -> str:
    name = Path_name_safe(name)
    name = re.sub(r"[^\w.\-]+", "_", name)
    return name[:180] or f"file_{uuid4().hex[:8]}"


def Path_name_safe(name: str) -> str:
    return name.replace("\\", "/").split("/")[-1]


def is_allowed_upload(filename: str, content_type: str | None) -> bool:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in ALLOWED_EXTENSIONS:
        return True
    if content_type and content_type.split(";")[0].strip() in ALLOWED_MIME_TYPES:
        return True
    return False


def new_storage_name(original: str) -> str:
    ext = ""
    if "." in original:
        ext = "." + original.rsplit(".", 1)[-1].lower()
        if len(ext) > 10 or not re.match(r"^\.[a-z0-9]+$", ext):
            ext = ""
    # Short disk names avoid Windows MAX_PATH failures on long upload filenames
    return f"{uuid4().hex}{ext}"
