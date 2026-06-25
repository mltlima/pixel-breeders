from io import BytesIO

import pytest

from files.models import FileAsset
from files.services import storage
from files.services.streaming import (
    build_streaming_file_response,
    iter_storage_body,
    safe_content_disposition,
    sanitize_header_filename,
)


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("../secret.pdf", "secret.pdf"),
        (r"C:\fakepath\image.png", "image.png"),
        ("bad\r\nname.txt", "badname.txt"),
        ("\x00\x1f", "file"),
    ],
)
def test_sanitize_header_filename_strips_paths_and_control_characters(
    filename,
    expected,
):
    assert sanitize_header_filename(filename) == expected


def test_safe_content_disposition_builds_safe_header():
    header = safe_content_disposition("attachment", "../secret\r\n.pdf")

    assert header.startswith("attachment;")
    assert "secret.pdf" in header
    assert ".." not in header
    assert "\r" not in header
    assert "\n" not in header


def test_safe_content_disposition_rejects_unknown_disposition():
    with pytest.raises(ValueError):
        safe_content_disposition("form-data", "report.pdf")


class ChunkedBody:
    def __init__(self, content):
        self.content = content
        self.offset = 0
        self.closed = False
        self.read_sizes = []

    def read(self, size):
        self.read_sizes.append(size)
        chunk = self.content[self.offset : self.offset + size]
        self.offset += len(chunk)
        return chunk

    def close(self):
        self.closed = True


def test_iter_storage_body_reads_in_chunks_and_closes_body():
    body = ChunkedBody(b"abcdef")

    chunks = list(iter_storage_body(body, chunk_size=2))

    assert chunks == [b"ab", b"cd", b"ef"]
    assert body.closed is True
    assert body.read_sizes == [2, 2, 2, 2]


def test_streaming_response_headers_do_not_expose_storage_keys():
    secret_key = "files/secret-file/versions/secret-version/object.pdf"
    asset = FileAsset(
        original_filename="report.pdf",
        current_storage_key=secret_key,
        current_mime_type="application/pdf",
        current_size=5,
        current_version_number=1,
    )
    storage_stream = storage.StorageObjectStream(
        body=BytesIO(b"hello"),
        content_type="application/pdf",
        content_length=5,
    )

    response = build_streaming_file_response(
        asset,
        storage_stream,
        disposition="inline",
    )

    serialized_headers = str(dict(response.headers))
    assert secret_key not in serialized_headers
    assert response.headers["Content-Disposition"].startswith("inline;")
    assert response.headers["Content-Type"] == "application/pdf"
    assert response.headers["Content-Length"] == "5"
