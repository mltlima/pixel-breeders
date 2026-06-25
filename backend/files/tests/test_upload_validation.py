import hashlib

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import serializers

from files.validators import validate_uploaded_file


PNG_CONTENT = b"\x89PNG\r\n\x1a\npng-body"
JPG_CONTENT = b"\xff\xd8\xff\xe0jpg-body\xff\xd9"
PDF_CONTENT = b"%PDF-1.7\npdf-body"
TXT_CONTENT = b"plain text\nwith utf-8"


def upload(name, content, content_type):
    return SimpleUploadedFile(name, content, content_type=content_type)


@pytest.mark.parametrize(
    ("name", "content", "content_type", "expected_extension", "expected_mime_type"),
    [
        ("image.png", PNG_CONTENT, "image/png", "png", "image/png"),
        ("image.jpg", JPG_CONTENT, "image/jpeg", "jpg", "image/jpeg"),
        ("report.pdf", PDF_CONTENT, "application/pdf", "pdf", "application/pdf"),
        ("notes.txt", TXT_CONTENT, "text/plain", "txt", "text/plain"),
    ],
)
def test_validate_uploaded_file_accepts_allowed_files(
    name,
    content,
    content_type,
    expected_extension,
    expected_mime_type,
):
    uploaded_file = upload(name, content, content_type)

    validated = validate_uploaded_file(uploaded_file)

    assert validated.original_filename == name
    assert validated.extension == expected_extension
    assert validated.mime_type == expected_mime_type
    assert validated.size == len(content)
    assert validated.checksum_sha256 == hashlib.sha256(content).hexdigest()
    assert uploaded_file.read() == content


@pytest.mark.parametrize(
    ("name", "content", "content_type"),
    [
        ("empty.txt", b"", "text/plain"),
        ("script.exe", b"MZ executable", "application/octet-stream"),
        ("image.jpeg", JPG_CONTENT, "image/jpeg"),
        ("archive.tar.pdf", PDF_CONTENT, "application/pdf"),
        ("report.pdf.exe", PDF_CONTENT, "application/pdf"),
        ("image.png", PNG_CONTENT, "application/octet-stream"),
        ("report.pdf", PDF_CONTENT, "image/png"),
        ("image.png", b"not a png", "image/png"),
        ("image.jpg", b"\xff\xd8\xffmissing-end", "image/jpeg"),
        ("report.pdf", b"not a pdf", "application/pdf"),
        ("notes.txt", b"hello\x00world", "text/plain"),
        ("notes.txt", b"\xff\xfe\x00", "text/plain"),
    ],
)
def test_validate_uploaded_file_rejects_invalid_files(name, content, content_type):
    with pytest.raises(serializers.ValidationError):
        validate_uploaded_file(upload(name, content, content_type))


def test_validate_uploaded_file_rejects_oversized_files(settings):
    settings.MAX_UPLOAD_SIZE_MB = 1
    content = b"%PDF-1.7\n" + (b"x" * (1024 * 1024))

    with pytest.raises(serializers.ValidationError):
        validate_uploaded_file(upload("large.pdf", content, "application/pdf"))


@pytest.mark.parametrize(
    ("name", "expected_filename"),
    [
        ("../secret.pdf", "secret.pdf"),
        (r"C:\fakepath\image.png", "image.png"),
    ],
)
def test_validate_uploaded_file_sanitizes_path_like_filenames(
    name,
    expected_filename,
):
    content = PDF_CONTENT if expected_filename.endswith(".pdf") else PNG_CONTENT
    content_type = "application/pdf" if expected_filename.endswith(".pdf") else "image/png"

    validated = validate_uploaded_file(upload(name, content, content_type))

    assert validated.original_filename == expected_filename


def test_validate_uploaded_file_truncates_long_filenames():
    name = f"{'a' * 300}.txt"

    validated = validate_uploaded_file(upload(name, TXT_CONTENT, "text/plain"))

    assert len(validated.original_filename) == 255
    assert validated.original_filename.endswith(".txt")
