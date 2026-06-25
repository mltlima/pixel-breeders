from io import BytesIO

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from files.services import storage


def make_client_error(code, operation="GetObject"):
    return ClientError(
        {
            "Error": {
                "Code": code,
                "Message": "simulated storage error",
            },
        },
        operation,
    )


def test_build_storage_client_uses_minio_settings(monkeypatch, settings):
    captured = {}
    fake_client = object()

    def fake_boto3_client(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return fake_client

    settings.MINIO_ENDPOINT_URL = "http://minio:9000"
    settings.MINIO_ACCESS_KEY = "access-key"
    settings.MINIO_SECRET_KEY = "secret-key"
    settings.MINIO_USE_SSL = True
    monkeypatch.setattr(storage.boto3, "client", fake_boto3_client)

    client = storage.build_storage_client()

    assert client is fake_client
    assert captured["args"] == ("s3",)
    assert captured["kwargs"]["endpoint_url"] == "http://minio:9000"
    assert captured["kwargs"]["aws_access_key_id"] == "access-key"
    assert captured["kwargs"]["aws_secret_access_key"] == "secret-key"
    assert captured["kwargs"]["use_ssl"] is True
    assert captured["kwargs"]["region_name"] == "us-east-1"
    assert captured["kwargs"]["config"].signature_version == "s3v4"
    assert captured["kwargs"]["config"].s3["addressing_style"] == "path"


class FakeStorageClient:
    def __init__(self):
        self.calls = []

    def head_bucket(self, **kwargs):
        self.calls.append(("head_bucket", kwargs))
        return {}

    def upload_fileobj(self, fileobj, bucket, key, **kwargs):
        self.calls.append(("upload_fileobj", fileobj, bucket, key, kwargs))

    def get_object(self, **kwargs):
        self.calls.append(("get_object", kwargs))
        return {
            "Body": ReadForbiddenBody(),
            "ContentType": "text/plain",
            "ContentLength": 5,
            "ETag": '"abc123"',
            "Metadata": {"purpose": "test"},
        }

    def delete_object(self, **kwargs):
        self.calls.append(("delete_object", kwargs))
        return {}

    def head_object(self, **kwargs):
        self.calls.append(("head_object", kwargs))
        return {
            "ContentType": "application/pdf",
            "ContentLength": 123,
            "ETag": '"def456"',
            "Metadata": {"version": "1"},
        }


class ReadForbiddenBody:
    def read(self, *args, **kwargs):
        raise AssertionError("open_stream must not read the object body")


def test_check_bucket_access_calls_head_bucket():
    fake_client = FakeStorageClient()

    assert storage.check_bucket_access(
        client=fake_client,
        bucket_name="private-bucket",
    )

    assert fake_client.calls == [("head_bucket", {"Bucket": "private-bucket"})]


def test_upload_fileobj_passes_file_bucket_key_and_extra_args():
    fake_client = FakeStorageClient()
    fileobj = BytesIO(b"hello")

    result = storage.upload_fileobj(
        fileobj,
        "files/key.txt",
        content_type="text/plain",
        metadata={"number": 1},
        client=fake_client,
        bucket_name="private-bucket",
    )

    assert result == "files/key.txt"
    assert fake_client.calls == [
        (
            "upload_fileobj",
            fileobj,
            "private-bucket",
            "files/key.txt",
            {
                "ExtraArgs": {
                    "ContentType": "text/plain",
                    "Metadata": {"number": "1"},
                },
            },
        )
    ]


def test_upload_fileobj_omits_extra_args_when_unused():
    fake_client = FakeStorageClient()
    fileobj = BytesIO(b"hello")

    storage.upload_fileobj(
        fileobj,
        "files/key.bin",
        client=fake_client,
        bucket_name="private-bucket",
    )

    assert fake_client.calls == [
        (
            "upload_fileobj",
            fileobj,
            "private-bucket",
            "files/key.bin",
            {},
        )
    ]


def test_open_stream_returns_metadata_without_reading_body():
    fake_client = FakeStorageClient()

    stream = storage.open_stream(
        "files/key.txt",
        client=fake_client,
        bucket_name="private-bucket",
    )

    assert isinstance(stream.body, ReadForbiddenBody)
    assert stream.content_type == "text/plain"
    assert stream.content_length == 5
    assert stream.etag == '"abc123"'
    assert stream.metadata == {"purpose": "test"}
    assert fake_client.calls == [
        ("get_object", {"Bucket": "private-bucket", "Key": "files/key.txt"})
    ]


def test_delete_object_calls_s3_delete_object():
    fake_client = FakeStorageClient()

    assert (
        storage.delete_object(
            "files/key.txt",
            client=fake_client,
            bucket_name="private-bucket",
        )
        is None
    )

    assert fake_client.calls == [
        ("delete_object", {"Bucket": "private-bucket", "Key": "files/key.txt"})
    ]


def test_get_object_metadata_returns_head_object_metadata():
    fake_client = FakeStorageClient()

    metadata = storage.get_object_metadata(
        "files/key.pdf",
        client=fake_client,
        bucket_name="private-bucket",
    )

    assert metadata.content_type == "application/pdf"
    assert metadata.content_length == 123
    assert metadata.etag == '"def456"'
    assert metadata.metadata == {"version": "1"}
    assert fake_client.calls == [
        ("head_object", {"Bucket": "private-bucket", "Key": "files/key.pdf"})
    ]


class ErroringClient:
    def __init__(self, method_name, exc):
        self.method_name = method_name
        self.exc = exc

    def head_bucket(self, **kwargs):
        if self.method_name == "head_bucket":
            raise self.exc

    def upload_fileobj(self, *args, **kwargs):
        if self.method_name == "upload_fileobj":
            raise self.exc

    def get_object(self, **kwargs):
        if self.method_name == "get_object":
            raise self.exc

    def delete_object(self, **kwargs):
        if self.method_name == "delete_object":
            raise self.exc

    def head_object(self, **kwargs):
        if self.method_name == "head_object":
            raise self.exc


def test_open_stream_maps_not_found_client_error():
    client = ErroringClient("get_object", make_client_error("NoSuchKey"))

    with pytest.raises(storage.StorageObjectNotFound):
        storage.open_stream(
            "files/missing.txt",
            client=client,
            bucket_name="private-bucket",
        )


def test_get_object_metadata_maps_not_found_client_error():
    client = ErroringClient("head_object", make_client_error("404", "HeadObject"))

    with pytest.raises(storage.StorageObjectNotFound):
        storage.get_object_metadata(
            "files/missing.txt",
            client=client,
            bucket_name="private-bucket",
        )


def test_check_bucket_access_maps_forbidden_or_missing_bucket():
    client = ErroringClient("head_bucket", make_client_error("403", "HeadBucket"))

    with pytest.raises(storage.StorageBucketAccessError):
        storage.check_bucket_access(client=client, bucket_name="private-bucket")


def test_storage_operations_map_endpoint_errors_to_unavailable():
    client = ErroringClient(
        "upload_fileobj",
        EndpointConnectionError(endpoint_url="http://minio:9000"),
    )

    with pytest.raises(storage.StorageUnavailableError):
        storage.upload_fileobj(
            BytesIO(b"hello"),
            "files/key.txt",
            client=client,
            bucket_name="private-bucket",
        )


def test_storage_operations_map_other_client_errors_to_service_error():
    client = ErroringClient("head_object", make_client_error("500", "HeadObject"))

    with pytest.raises(storage.StorageServiceError):
        storage.get_object_metadata(
            "files/key.txt",
            client=client,
            bucket_name="private-bucket",
        )


def test_delete_object_treats_missing_object_as_idempotent_success():
    client = ErroringClient("delete_object", make_client_error("404", "DeleteObject"))

    assert (
        storage.delete_object(
            "files/missing.txt",
            client=client,
            bucket_name="private-bucket",
        )
        is None
    )
