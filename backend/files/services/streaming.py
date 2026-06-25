import re
from pathlib import PurePosixPath

from django.http import StreamingHttpResponse
from django.utils.http import content_disposition_header

from files.services import storage


SUPPORTED_PREVIEW_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "application/pdf",
    "text/plain",
}
DEFAULT_STREAM_CHUNK_SIZE = 64 * 1024
SAFE_FALLBACK_CONTENT_TYPE = "application/octet-stream"
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")


def open_current_file_stream(file_asset):
    return storage.open_stream(file_asset.current_storage_key)


def iter_storage_body(body, chunk_size=DEFAULT_STREAM_CHUNK_SIZE):
    try:
        while True:
            chunk = body.read(chunk_size)

            if not chunk:
                break

            yield chunk
    finally:
        close = getattr(body, "close", None)

        if callable(close):
            close()


def build_streaming_file_response(file_asset, storage_stream, disposition):
    content_type = (
        file_asset.current_mime_type
        or storage_stream.content_type
        or SAFE_FALLBACK_CONTENT_TYPE
    )
    response = StreamingHttpResponse(
        iter_storage_body(storage_stream.body),
        content_type=content_type,
    )
    response.headers["Content-Disposition"] = safe_content_disposition(
        disposition,
        file_asset.original_filename,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"

    if storage_stream.content_length is not None:
        response.headers["Content-Length"] = str(storage_stream.content_length)

    return response


def safe_content_disposition(disposition, filename):
    if disposition not in {"attachment", "inline"}:
        raise ValueError("Content disposition must be attachment or inline.")

    safe_filename = sanitize_header_filename(filename)
    return content_disposition_header(
        as_attachment=(disposition == "attachment"),
        filename=safe_filename,
    )


def sanitize_header_filename(filename):
    normalized = str(filename or "").replace("\\", "/")
    basename = PurePosixPath(normalized).name
    basename = _CONTROL_CHAR_RE.sub("", basename).strip()
    return basename or "file"
