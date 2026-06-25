import re
from dataclasses import dataclass, field
from uuid import UUID, uuid4

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.client import Config
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    NoCredentialsError,
    PartialCredentialsError,
    ReadTimeoutError,
)
from django.conf import settings


_SAFE_EXTENSION_RE = re.compile(r"^[a-z0-9]{1,16}$")
_OBJECT_NOT_FOUND_CODES = {"404", "NoSuchKey", "NotFound"}
_BUCKET_ACCESS_CODES = {"403", "404", "NoSuchBucket", "NotFound"}
_UNAVAILABLE_EXCEPTIONS = (
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    NoCredentialsError,
    PartialCredentialsError,
    ReadTimeoutError,
)


class StorageServiceError(Exception):
    pass


class StorageObjectNotFound(StorageServiceError):
    pass


class StorageBucketAccessError(StorageServiceError):
    pass


class StorageUnavailableError(StorageServiceError):
    pass


@dataclass(frozen=True)
class StorageObjectStream:
    body: object
    content_type: str | None = None
    content_length: int | None = None
    etag: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class StorageObjectMetadata:
    content_type: str | None = None
    content_length: int | None = None
    etag: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


def build_storage_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.MINIO_ENDPOINT_URL,
        aws_access_key_id=settings.MINIO_ACCESS_KEY,
        aws_secret_access_key=settings.MINIO_SECRET_KEY,
        use_ssl=settings.MINIO_USE_SSL,
        region_name="us-east-1",
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
        ),
    )


def check_bucket_access(*, client=None, bucket_name=None):
    resolved_client = _resolve_client(client)
    resolved_bucket_name = _resolve_bucket_name(bucket_name)

    try:
        resolved_client.head_bucket(Bucket=resolved_bucket_name)
    except ClientError as exc:
        _raise_bucket_client_error(
            exc,
            operation="check bucket access",
            bucket_name=resolved_bucket_name,
        )
    except _UNAVAILABLE_EXCEPTIONS as exc:
        _raise_unavailable_error(
            exc,
            operation="check bucket access",
            bucket_name=resolved_bucket_name,
        )
    except BotoCoreError as exc:
        _raise_service_error(
            exc,
            operation="check bucket access",
            bucket_name=resolved_bucket_name,
        )

    return True


def generate_storage_key(*, file_id=None, version_id=None, extension=None):
    file_uuid = _coerce_uuid(file_id)
    version_uuid = _coerce_uuid(version_id)
    object_uuid = uuid4()
    normalized_extension = _normalize_extension(extension)

    return (
        f"files/{file_uuid}/versions/{version_uuid}/"
        f"{object_uuid}{normalized_extension}"
    )


def upload_fileobj(
    fileobj,
    key,
    *,
    content_type=None,
    metadata=None,
    client=None,
    bucket_name=None,
):
    resolved_client = _resolve_client(client)
    resolved_bucket_name = _resolve_bucket_name(bucket_name)
    extra_args = _build_upload_extra_args(content_type=content_type, metadata=metadata)

    try:
        if extra_args:
            resolved_client.upload_fileobj(
                fileobj,
                resolved_bucket_name,
                key,
                ExtraArgs=extra_args,
            )
        else:
            resolved_client.upload_fileobj(fileobj, resolved_bucket_name, key)
    except ClientError as exc:
        _raise_object_client_error(
            exc,
            operation="upload object",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except _UNAVAILABLE_EXCEPTIONS as exc:
        _raise_unavailable_error(
            exc,
            operation="upload object",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except (BotoCoreError, S3UploadFailedError) as exc:
        _raise_service_error(
            exc,
            operation="upload object",
            bucket_name=resolved_bucket_name,
            key=key,
        )

    return key


def open_stream(key, *, client=None, bucket_name=None):
    resolved_client = _resolve_client(client)
    resolved_bucket_name = _resolve_bucket_name(bucket_name)

    try:
        response = resolved_client.get_object(Bucket=resolved_bucket_name, Key=key)
    except ClientError as exc:
        _raise_object_client_error(
            exc,
            operation="open object stream",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except _UNAVAILABLE_EXCEPTIONS as exc:
        _raise_unavailable_error(
            exc,
            operation="open object stream",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except BotoCoreError as exc:
        _raise_service_error(
            exc,
            operation="open object stream",
            bucket_name=resolved_bucket_name,
            key=key,
        )

    return StorageObjectStream(
        body=response["Body"],
        content_type=response.get("ContentType"),
        content_length=response.get("ContentLength"),
        etag=response.get("ETag"),
        metadata=response.get("Metadata") or {},
    )


def delete_object(key, *, client=None, bucket_name=None):
    resolved_client = _resolve_client(client)
    resolved_bucket_name = _resolve_bucket_name(bucket_name)

    try:
        resolved_client.delete_object(Bucket=resolved_bucket_name, Key=key)
    except ClientError as exc:
        if _client_error_code(exc) in _OBJECT_NOT_FOUND_CODES:
            return None

        _raise_object_client_error(
            exc,
            operation="delete object",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except _UNAVAILABLE_EXCEPTIONS as exc:
        _raise_unavailable_error(
            exc,
            operation="delete object",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except BotoCoreError as exc:
        _raise_service_error(
            exc,
            operation="delete object",
            bucket_name=resolved_bucket_name,
            key=key,
        )

    return None


def get_object_metadata(key, *, client=None, bucket_name=None):
    resolved_client = _resolve_client(client)
    resolved_bucket_name = _resolve_bucket_name(bucket_name)

    try:
        response = resolved_client.head_object(Bucket=resolved_bucket_name, Key=key)
    except ClientError as exc:
        _raise_object_client_error(
            exc,
            operation="get object metadata",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except _UNAVAILABLE_EXCEPTIONS as exc:
        _raise_unavailable_error(
            exc,
            operation="get object metadata",
            bucket_name=resolved_bucket_name,
            key=key,
        )
    except BotoCoreError as exc:
        _raise_service_error(
            exc,
            operation="get object metadata",
            bucket_name=resolved_bucket_name,
            key=key,
        )

    return StorageObjectMetadata(
        content_type=response.get("ContentType"),
        content_length=response.get("ContentLength"),
        etag=response.get("ETag"),
        metadata=response.get("Metadata") or {},
    )


def _resolve_client(client):
    if client is not None:
        return client
    return build_storage_client()


def _resolve_bucket_name(bucket_name):
    return bucket_name or settings.MINIO_BUCKET_NAME


def _coerce_uuid(value):
    if value is None:
        return uuid4()
    return UUID(str(value))


def _normalize_extension(extension):
    if extension is None:
        return ""

    normalized = str(extension).strip().lower()
    if not normalized:
        raise ValueError("Storage extension cannot be empty.")

    if normalized.startswith("."):
        normalized = normalized[1:]

    if not _SAFE_EXTENSION_RE.fullmatch(normalized):
        raise ValueError("Storage extension must be a safe extension token.")

    return f".{normalized}"


def _build_upload_extra_args(*, content_type, metadata):
    extra_args = {}

    if content_type:
        extra_args["ContentType"] = content_type

    if metadata:
        extra_args["Metadata"] = {
            str(key): str(value) for key, value in metadata.items()
        }

    return extra_args


def _client_error_code(exc):
    return str(exc.response.get("Error", {}).get("Code", ""))


def _raise_bucket_client_error(exc, *, operation, bucket_name):
    code = _client_error_code(exc)

    if code in _BUCKET_ACCESS_CODES:
        raise StorageBucketAccessError(
            f"{operation} failed for bucket '{bucket_name}'."
        ) from exc

    raise StorageServiceError(
        f"{operation} failed for bucket '{bucket_name}'."
    ) from exc


def _raise_object_client_error(exc, *, operation, bucket_name, key):
    code = _client_error_code(exc)

    if code in _OBJECT_NOT_FOUND_CODES:
        raise StorageObjectNotFound(
            f"{operation} failed because object '{key}' was not found "
            f"in bucket '{bucket_name}'."
        ) from exc

    raise StorageServiceError(
        f"{operation} failed for object '{key}' in bucket '{bucket_name}'."
    ) from exc


def _raise_unavailable_error(exc, *, operation, bucket_name, key=None):
    target = f"object '{key}' in bucket '{bucket_name}'" if key else f"bucket '{bucket_name}'"
    raise StorageUnavailableError(f"{operation} failed for {target}.") from exc


def _raise_service_error(exc, *, operation, bucket_name, key=None):
    target = f"object '{key}' in bucket '{bucket_name}'" if key else f"bucket '{bucket_name}'"
    raise StorageServiceError(f"{operation} failed for {target}.") from exc
