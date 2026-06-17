"""
IsoCDR File Utilities
Helper functions for file operations.
"""

import hashlib
import mimetypes
import uuid
from pathlib import Path
from typing import Tuple

from app.config import settings


def generate_process_id() -> str:
    """Generate a unique processing ID."""
    return str(uuid.uuid4())


def compute_sha256(file_path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def validate_file_extension(filename: str) -> Tuple[bool, str]:
    """Validate file extension is allowed."""
    ext = Path(filename).suffix.lower()
    if ext in settings.ALLOWED_EXTENSIONS:
        return True, ext
    return False, ext


def validate_mime_type(filename: str, content_type: str = None) -> Tuple[bool, str]:
    """Validate MIME type."""
    if content_type and content_type in settings.ALLOWED_MIME_TYPES:
        return True, content_type
    guessed, _ = mimetypes.guess_type(filename)
    if guessed and guessed in settings.ALLOWED_MIME_TYPES:
        return True, guessed
    return False, content_type or guessed or "unknown"


def get_quarantine_path(process_id: str, filename: str) -> Path:
    """Get quarantine storage path for a file."""
    qdir = settings.QUARANTINE_DIR / process_id
    qdir.mkdir(parents=True, exist_ok=True)
    return qdir / filename


def get_output_path(process_id: str, filename: str) -> Path:
    """Get output path for sanitized file."""
    odir = settings.OUTPUT_DIR / process_id
    odir.mkdir(parents=True, exist_ok=True)
    return odir / filename


def cleanup_process_files(process_id: str):
    """Clean up temporary files for a process."""
    import shutil
    qdir = settings.QUARANTINE_DIR / process_id
    if qdir.exists():
        shutil.rmtree(qdir, ignore_errors=True)
