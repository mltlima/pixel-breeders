import hashlib
from dataclasses import dataclass
from pathlib import PurePosixPath

from django.conf import settings
from rest_framework import serializers


MAX_FILENAME_LENGTH = 255

ALLOWED_UPLOAD_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
}


@dataclass(frozen=True)
class ValidatedUpload:
    original_filename: str
    extension: str
    mime_type: str
    size: int
    checksum_sha256: str


def validate_uploaded_file(uploaded_file):
    if uploaded_file is None:
        raise serializers.ValidationError("No file was submitted.")

    filename = sanitize_original_filename(uploaded_file.name)
    extension = get_safe_extension(filename)
    expected_mime_type = ALLOWED_UPLOAD_TYPES[extension]
    content_type = normalize_content_type(getattr(uploaded_file, "content_type", ""))
    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    declared_size = getattr(uploaded_file, "size", None)

    if declared_size == 0:
        raise serializers.ValidationError("Uploaded file cannot be empty.")

    if declared_size is not None and declared_size > max_size:
        raise serializers.ValidationError(
            f"Uploaded file cannot exceed {settings.MAX_UPLOAD_SIZE_MB}MB."
        )

    if content_type != expected_mime_type:
        raise serializers.ValidationError("Uploaded file type is not allowed.")

    try:
        content = uploaded_file.read()
    finally:
        reset_upload_stream(uploaded_file)

    size = len(content)

    if size == 0:
        raise serializers.ValidationError("Uploaded file cannot be empty.")

    if size > max_size:
        raise serializers.ValidationError(
            f"Uploaded file cannot exceed {settings.MAX_UPLOAD_SIZE_MB}MB."
        )

    if not content_matches_extension(extension, content):
        raise serializers.ValidationError(
            "Uploaded file content does not match the selected file type."
        )

    return ValidatedUpload(
        original_filename=filename,
        extension=extension.removeprefix("."),
        mime_type=expected_mime_type,
        size=size,
        checksum_sha256=hashlib.sha256(content).hexdigest(),
    )


def sanitize_original_filename(filename):
    normalized = str(filename or "").replace("\\", "/").strip()
    basename = PurePosixPath(normalized).name.strip()

    if not basename or basename in {".", ".."}:
        raise serializers.ValidationError("Uploaded file must include a filename.")

    suffix = PurePosixPath(basename).suffix
    stem = basename[: -len(suffix)] if suffix else basename

    if suffix and len(stem) + len(suffix) > MAX_FILENAME_LENGTH:
        stem = stem[: MAX_FILENAME_LENGTH - len(suffix)]
        basename = f"{stem}{suffix}"
    elif len(basename) > MAX_FILENAME_LENGTH:
        basename = basename[:MAX_FILENAME_LENGTH]

    return basename


def get_safe_extension(filename):
    path = PurePosixPath(filename)
    suffixes = path.suffixes

    if len(suffixes) != 1:
        raise serializers.ValidationError("Uploaded file extension is not allowed.")

    extension = suffixes[0].lower()

    if extension not in ALLOWED_UPLOAD_TYPES:
        raise serializers.ValidationError("Uploaded file extension is not allowed.")

    return extension


def normalize_content_type(content_type):
    return str(content_type or "").split(";", 1)[0].strip().lower()


def content_matches_extension(extension, content):
    if extension == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")

    if extension == ".jpg":
        return content.startswith(b"\xff\xd8\xff") and content.endswith(b"\xff\xd9")

    if extension == ".pdf":
        return content.startswith(b"%PDF-")

    if extension == ".txt":
        if b"\x00" in content:
            return False

        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            return False

        return True

    return False


def reset_upload_stream(uploaded_file):
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
