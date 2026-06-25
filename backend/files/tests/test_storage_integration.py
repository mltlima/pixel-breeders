import os
import time
from io import BytesIO

import pytest

from files.services import storage


pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    os.environ.get("RUN_MINIO_STORAGE_INTEGRATION") != "1",
    reason="Set RUN_MINIO_STORAGE_INTEGRATION=1 to run MinIO integration smoke test.",
)
def test_minio_storage_service_smoke():
    wait_for_bucket_access()
    key = storage.generate_storage_key(extension="txt")

    try:
        storage.upload_fileobj(
            BytesIO(b"hello"),
            key,
            content_type="text/plain",
            metadata={"test": "storage-smoke"},
        )

        metadata = storage.get_object_metadata(key)
        assert metadata.content_type == "text/plain"
        assert metadata.content_length == 5
        assert metadata.metadata == {"test": "storage-smoke"}

        stream = storage.open_stream(key)
        assert stream.content_type == "text/plain"
        assert stream.content_length == 5
        assert stream.body.read() == b"hello"
    finally:
        storage.delete_object(key)

    with pytest.raises(storage.StorageObjectNotFound):
        storage.get_object_metadata(key)


def wait_for_bucket_access(timeout_seconds=30):
    deadline = time.monotonic() + timeout_seconds

    while True:
        try:
            storage.check_bucket_access()
            return
        except storage.StorageServiceError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)
