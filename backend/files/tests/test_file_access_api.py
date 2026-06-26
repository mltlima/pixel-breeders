import json
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.core import signing
from django.utils import timezone

from files.models import FileAsset, FileVersion
from files.services import storage
from files.services import streaming
from files.services import metadata_cache
from files.services.expiring_links import DOWNLOAD_LINK_SALT
from files import views as file_views
from files.views import (
    AuthenticatedFileAPIView,
    FileCollectionView,
    FileDetailView,
    FileDownloadView,
    FileExpiringDownloadLinkView,
    FilePreviewView,
)


pytestmark = pytest.mark.django_db


def create_user(email="person@example.com"):
    return get_user_model().objects.create_user(
        email=email,
        password="strong-passphrase-123",
    )


def create_file_asset(
    user,
    *,
    name="report.pdf",
    mime_type="application/pdf",
    size=17,
    deleted=False,
    deleted_by=None,
):
    storage_key = f"files/{uuid4()}/versions/{uuid4()}/{uuid4()}.bin"
    asset = FileAsset.objects.create(
        user=user,
        original_filename=name,
        current_storage_key=storage_key,
        current_mime_type=mime_type,
        current_size=size,
        current_version_number=1,
        is_deleted=deleted,
        deleted_at=timezone.now() if deleted else None,
        deleted_by=deleted_by,
    )
    FileVersion.objects.create(
        file=asset,
        version_number=1,
        storage_key=storage_key,
        mime_type=mime_type,
        size=size,
        original_filename=name,
        checksum_sha256="a" * 64,
    )
    return asset


class FakeStorageBody:
    def __init__(self, content):
        self.content = content
        self.offset = 0
        self.closed = False

    def read(self, size=-1):
        if size is None or size < 0:
            size = len(self.content) - self.offset

        chunk = self.content[self.offset : self.offset + size]
        self.offset += len(chunk)
        return chunk

    def close(self):
        self.closed = True


class FailingCache:
    def get(self, key):
        raise RuntimeError("cache get failed")

    def set(self, key, value, timeout=None):
        raise RuntimeError("cache set failed")

    def delete(self, key):
        raise RuntimeError("cache delete failed")


def install_storage_stream(monkeypatch, content=b"stored file bytes"):
    calls = []
    bodies = []

    def fake_open_stream(key):
        calls.append(key)
        body = FakeStorageBody(content)
        bodies.append(body)
        return storage.StorageObjectStream(
            body=body,
            content_type="application/octet-stream",
            content_length=len(content),
        )

    monkeypatch.setattr(streaming.storage, "open_stream", fake_open_stream)
    return calls, bodies


def assert_response_does_not_expose_storage(response, asset):
    serialized = json.dumps(response.json())
    assert "storage_key" not in serialized
    assert "current_storage_key" not in serialized
    assert asset.current_storage_key not in serialized
    assert "minio" not in serialized.lower()
    assert "bucket" not in serialized.lower()
    assert "credentials" not in serialized.lower()


def test_anonymous_file_endpoints_return_401(client):
    file_id = uuid4()
    endpoints = [
        ("get", "/api/files/"),
        ("get", f"/api/files/{file_id}/"),
        ("get", f"/api/files/{file_id}/download/"),
        ("get", f"/api/files/{file_id}/preview/"),
        ("delete", f"/api/files/{file_id}/"),
    ]

    for method_name, path in endpoints:
        response = getattr(client, method_name)(path, HTTP_HOST="localhost")

        assert response.status_code == 401
        assert response.json() == {
            "detail": "Authentication credentials were not provided.",
        }


def test_file_views_share_authenticated_base_view():
    for view_class in [
        FileCollectionView,
        FileDetailView,
        FileDownloadView,
        FileExpiringDownloadLinkView,
        FilePreviewView,
    ]:
        assert issubclass(view_class, AuthenticatedFileAPIView)


def test_list_returns_only_current_users_non_deleted_files(client):
    user = create_user()
    other_user = create_user("other@example.com")
    own_file = create_file_asset(user, name="own.pdf")
    create_file_asset(user, name="deleted.pdf", deleted=True, deleted_by=user)
    create_file_asset(other_user, name="other.pdf")
    client.force_login(user)

    response = client.get("/api/files/", HTTP_HOST="localhost")

    assert response.status_code == 200
    data = response.json()
    assert [item["id"] for item in data] == [str(own_file.id)]
    assert data[0] == {
        "id": str(own_file.id),
        "original_filename": "own.pdf",
        "mime_type": "application/pdf",
        "size": 17,
        "current_version_number": 1,
        "uploaded_at": data[0]["uploaded_at"],
        "updated_at": data[0]["updated_at"],
    }
    assert "version" not in data[0]
    assert_response_does_not_expose_storage(response, own_file)


def test_first_list_request_populates_file_list_cache(client, monkeypatch):
    user = create_user()
    own_file = create_file_asset(user, name="own.pdf")
    cached_payloads = []
    client.force_login(user)

    monkeypatch.setattr(file_views, "get_cached_file_list", lambda _user_id: None)
    monkeypatch.setattr(
        file_views,
        "set_cached_file_list",
        lambda user_id, payload: cached_payloads.append((user_id, payload)),
    )

    response = client.get("/api/files/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert cached_payloads == [(user.id, response.json())]
    assert cached_payloads[0][1][0]["id"] == str(own_file.id)


def test_second_list_request_can_return_cached_metadata(client, monkeypatch):
    user = create_user()
    cached_payload = [
        {
            "id": str(uuid4()),
            "original_filename": "cached.pdf",
            "mime_type": "application/pdf",
            "size": 123,
            "current_version_number": 1,
            "uploaded_at": "2026-06-25T12:00:00Z",
            "updated_at": "2026-06-25T12:00:00Z",
        }
    ]
    client.force_login(user)

    def fail_if_database_is_queried(_user):
        raise AssertionError("cached file list should not query active files")

    monkeypatch.setattr(file_views, "get_cached_file_list", lambda _user_id: cached_payload)
    monkeypatch.setattr(file_views, "active_files_for_user", fail_if_database_is_queried)

    response = client.get("/api/files/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.json() == cached_payload


def test_user_a_cached_list_never_leaks_to_user_b(client, monkeypatch):
    user_a = create_user()
    user_b = create_user("other@example.com")
    user_a_payload = [
        {
            "id": str(uuid4()),
            "original_filename": "user-a.pdf",
            "mime_type": "application/pdf",
            "size": 123,
            "current_version_number": 1,
            "uploaded_at": "2026-06-25T12:00:00Z",
            "updated_at": "2026-06-25T12:00:00Z",
        }
    ]
    client.force_login(user_b)

    def get_cached_file_list(user_id):
        if user_id == user_a.id:
            return user_a_payload
        return None

    monkeypatch.setattr(file_views, "get_cached_file_list", get_cached_file_list)
    monkeypatch.setattr(file_views, "set_cached_file_list", lambda *_args: None)

    response = client.get("/api/files/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.json() == []


def test_redis_failure_still_returns_database_backed_list(client, monkeypatch):
    user = create_user()
    own_file = create_file_asset(user, name="own.pdf")
    client.force_login(user)
    monkeypatch.setattr(metadata_cache, "cache", FailingCache())

    response = client.get("/api/files/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [str(own_file.id)]


def test_detail_returns_own_file_metadata_without_storage_details(client):
    user = create_user()
    asset = create_file_asset(user)
    client.force_login(user)

    response = client.get(f"/api/files/{asset.id}/", HTTP_HOST="localhost")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(asset.id)
    assert data["original_filename"] == "report.pdf"
    assert data["mime_type"] == "application/pdf"
    assert data["size"] == 17
    assert data["current_version_number"] == 1
    assert "version" not in data
    assert_response_does_not_expose_storage(response, asset)


def test_detail_returns_404_for_other_user_deleted_missing_and_invalid_ids(client):
    user = create_user()
    other_user = create_user("other@example.com")
    other_asset = create_file_asset(other_user)
    deleted_asset = create_file_asset(user, deleted=True, deleted_by=user)
    client.force_login(user)

    for file_id in [other_asset.id, deleted_asset.id, uuid4(), "not-a-uuid"]:
        response = client.get(f"/api/files/{file_id}/", HTTP_HOST="localhost")

        assert response.status_code == 404
        assert response.json() == {"detail": "Not found."}


def test_download_streams_own_file_with_attachment_headers(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user, name="report.pdf", mime_type="application/pdf")
    calls, bodies = install_storage_stream(monkeypatch, content=b"download-body")
    client.force_login(user)

    response = client.get(f"/api/files/{asset.id}/download/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.streaming is True
    assert b"".join(response.streaming_content) == b"download-body"
    assert calls == [asset.current_storage_key]
    assert bodies[0].closed is True
    assert response.headers["Content-Type"] == "application/pdf"
    assert response.headers["Content-Length"] == str(len(b"download-body"))
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Content-Disposition"].startswith("attachment;")
    assert "report.pdf" in response.headers["Content-Disposition"]


def test_download_returns_404_for_other_user_and_deleted_files(client, monkeypatch):
    user = create_user()
    other_user = create_user("other@example.com")
    other_asset = create_file_asset(other_user)
    deleted_asset = create_file_asset(user, deleted=True, deleted_by=user)
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)

    for file_id in [other_asset.id, deleted_asset.id]:
        response = client.get(f"/api/files/{file_id}/download/", HTTP_HOST="localhost")

        assert response.status_code == 404
        assert response.json() == {"detail": "Not found."}

    assert calls == []


def get_download_link_token(response):
    parsed_url = urlparse(response.json()["url"])
    return parse_qs(parsed_url.query)["token"][0]


def make_download_link_token(*, file_id, user_id, purpose="download"):
    return signing.dumps(
        {
            "file_id": str(file_id),
            "user_id": str(user_id),
            "purpose": purpose,
        },
        salt=DOWNLOAD_LINK_SALT,
    )


def test_create_expiring_download_link_returns_safe_temporary_url(client, settings):
    settings.EXPIRING_DOWNLOAD_LINK_TTL_SECONDS = 300
    user = create_user()
    asset = create_file_asset(user)
    client.force_login(user)

    response = client.post(f"/api/files/{asset.id}/download-link/", HTTP_HOST="localhost")

    assert response.status_code == 200
    data = response.json()
    assert data["expires_in_seconds"] == 300
    assert data["expires_at"]
    assert data["url"].startswith(
        f"http://localhost/api/files/{asset.id}/download-link/?token="
    )
    assert_response_does_not_expose_storage(response, asset)

    token = get_download_link_token(response)
    payload = signing.loads(token, salt=DOWNLOAD_LINK_SALT)
    assert payload == {
        "file_id": str(asset.id),
        "user_id": str(user.id),
        "purpose": "download",
    }


def test_create_expiring_download_link_requires_authentication(client):
    file_id = uuid4()

    response = client.post(f"/api/files/{file_id}/download-link/", HTTP_HOST="localhost")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Authentication credentials were not provided.",
    }


def test_create_expiring_download_link_returns_404_for_unavailable_files(client):
    user = create_user()
    other_user = create_user("other@example.com")
    other_asset = create_file_asset(other_user)
    deleted_asset = create_file_asset(user, deleted=True, deleted_by=user)
    client.force_login(user)

    for file_id in [other_asset.id, deleted_asset.id, uuid4(), "not-a-uuid"]:
        response = client.post(f"/api/files/{file_id}/download-link/", HTTP_HOST="localhost")

        assert response.status_code == 404
        assert response.json() == {"detail": "Not found."}


def test_expiring_download_link_streams_own_file(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user, name="report.pdf", mime_type="application/pdf")
    calls, bodies = install_storage_stream(monkeypatch, content=b"linked-download")
    client.force_login(user)
    token = make_download_link_token(file_id=asset.id, user_id=user.id)

    response = client.get(
        f"/api/files/{asset.id}/download-link/",
        {"token": token},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 200
    assert response.streaming is True
    assert b"".join(response.streaming_content) == b"linked-download"
    assert calls == [asset.current_storage_key]
    assert bodies[0].closed is True
    assert response.headers["Content-Type"] == "application/pdf"
    assert response.headers["Content-Disposition"].startswith("attachment;")
    assert "report.pdf" in response.headers["Content-Disposition"]


def test_expiring_download_link_requires_authenticated_session(client):
    user = create_user()
    asset = create_file_asset(user)
    token = make_download_link_token(file_id=asset.id, user_id=user.id)

    response = client.get(
        f"/api/files/{asset.id}/download-link/",
        {"token": token},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Authentication credentials were not provided.",
    }


def test_expiring_download_link_returns_404_for_wrong_authenticated_user(client, monkeypatch):
    user = create_user()
    other_user = create_user("other@example.com")
    asset = create_file_asset(user)
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(other_user)
    token = make_download_link_token(file_id=asset.id, user_id=user.id)

    response = client.get(
        f"/api/files/{asset.id}/download-link/",
        {"token": token},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Not found."}
    assert calls == []


@pytest.mark.parametrize(
    "token_factory",
    [
        lambda asset, user: "not-a-valid-token",
        lambda asset, user: make_download_link_token(
            file_id=asset.id,
            user_id=user.id,
            purpose="preview",
        ),
        lambda asset, user: make_download_link_token(file_id=uuid4(), user_id=user.id),
        lambda asset, user: make_download_link_token(file_id=asset.id, user_id=999999),
    ],
)
def test_expiring_download_link_returns_404_for_invalid_tokens(
    client,
    monkeypatch,
    token_factory,
):
    user = create_user()
    asset = create_file_asset(user)
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)

    response = client.get(
        f"/api/files/{asset.id}/download-link/",
        {"token": token_factory(asset, user)},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Not found."}
    assert calls == []


def test_expiring_download_link_returns_404_for_expired_token(client, settings, monkeypatch):
    user = create_user()
    asset = create_file_asset(user)
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)
    token = make_download_link_token(file_id=asset.id, user_id=user.id)
    settings.EXPIRING_DOWNLOAD_LINK_TTL_SECONDS = -1

    response = client.get(
        f"/api/files/{asset.id}/download-link/",
        {"token": token},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Not found."}
    assert calls == []


def test_expiring_download_link_returns_404_for_deleted_and_missing_files(
    client,
    monkeypatch,
):
    user = create_user()
    deleted_asset = create_file_asset(user, deleted=True, deleted_by=user)
    missing_file_id = uuid4()
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)

    for file_id in [deleted_asset.id, missing_file_id]:
        token = make_download_link_token(file_id=file_id, user_id=user.id)
        response = client.get(
            f"/api/files/{file_id}/download-link/",
            {"token": token},
            HTTP_HOST="localhost",
        )

        assert response.status_code == 404
        assert response.json() == {"detail": "Not found."}

    assert calls == []


@pytest.mark.parametrize(
    "mime_type",
    ["image/png", "image/jpeg", "application/pdf", "text/plain"],
)
def test_preview_streams_supported_own_file_inline(client, monkeypatch, mime_type):
    user = create_user()
    asset = create_file_asset(user, name="preview.txt", mime_type=mime_type)
    calls, _bodies = install_storage_stream(monkeypatch, content=b"preview-body")
    client.force_login(user)

    response = client.get(f"/api/files/{asset.id}/preview/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.streaming is True
    assert b"".join(response.streaming_content) == b"preview-body"
    assert calls == [asset.current_storage_key]
    assert response.headers["Content-Type"] == mime_type
    assert response.headers["Content-Disposition"].startswith("inline;")
    assert "preview.txt" in response.headers["Content-Disposition"]


def test_preview_returns_404_for_other_user_and_deleted_files(client, monkeypatch):
    user = create_user()
    other_user = create_user("other@example.com")
    other_asset = create_file_asset(other_user)
    deleted_asset = create_file_asset(user, deleted=True, deleted_by=user)
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)

    for file_id in [other_asset.id, deleted_asset.id]:
        response = client.get(f"/api/files/{file_id}/preview/", HTTP_HOST="localhost")

        assert response.status_code == 404
        assert response.json() == {"detail": "Not found."}

    assert calls == []


def test_preview_returns_415_for_unsupported_file_type(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user, name="data.bin", mime_type="application/octet-stream")
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)

    response = client.get(f"/api/files/{asset.id}/preview/", HTTP_HOST="localhost")

    assert response.status_code == 415
    assert response.json() == {
        "detail": "Preview is not supported for this file type.",
    }
    assert calls == []


def test_delete_soft_deletes_own_file_and_hides_it_from_list(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user)
    invalidated_user_ids = []
    client.force_login(user)

    def fail_if_physical_delete_is_called(*args, **kwargs):
        raise AssertionError("soft delete must not delete MinIO objects")

    monkeypatch.setattr(storage, "delete_object", fail_if_physical_delete_is_called)
    monkeypatch.setattr(
        file_views,
        "invalidate_file_list_cache",
        lambda user_id: invalidated_user_ids.append(user_id),
    )

    response = client.delete(f"/api/files/{asset.id}/", HTTP_HOST="localhost")

    assert response.status_code == 204
    asset.refresh_from_db()
    assert asset.is_deleted is True
    assert asset.deleted_at is not None
    assert asset.deleted_by == user
    assert invalidated_user_ids == [user.id]

    list_response = client.get("/api/files/", HTTP_HOST="localhost")
    assert list_response.status_code == 200
    assert list_response.json() == []


def test_deleted_file_returns_404_for_all_file_actions(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user, deleted=True, deleted_by=user)
    calls, _bodies = install_storage_stream(monkeypatch)
    client.force_login(user)

    endpoints = [
        ("get", f"/api/files/{asset.id}/"),
        ("get", f"/api/files/{asset.id}/download/"),
        ("get", f"/api/files/{asset.id}/preview/"),
        ("delete", f"/api/files/{asset.id}/"),
    ]

    for method_name, path in endpoints:
        response = getattr(client, method_name)(path, HTTP_HOST="localhost")

        assert response.status_code == 404
        assert response.json() == {"detail": "Not found."}

    assert calls == []


def test_cross_user_delete_returns_404_and_does_not_modify_file(client):
    user = create_user()
    other_user = create_user("other@example.com")
    other_asset = create_file_asset(other_user)
    client.force_login(user)

    response = client.delete(f"/api/files/{other_asset.id}/", HTTP_HOST="localhost")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not found."}
    other_asset.refresh_from_db()
    assert other_asset.is_deleted is False
    assert other_asset.deleted_at is None
    assert other_asset.deleted_by is None


def test_storage_missing_object_returns_safe_404(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user)
    client.force_login(user)

    def fail_open_stream(_key):
        raise storage.StorageObjectNotFound("missing object in hidden bucket")

    monkeypatch.setattr(streaming.storage, "open_stream", fail_open_stream)

    response = client.get(f"/api/files/{asset.id}/download/", HTTP_HOST="localhost")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not found."}
    assert "hidden bucket" not in response.content.decode("utf-8")


def test_storage_unavailable_returns_safe_503(client, monkeypatch):
    user = create_user()
    asset = create_file_asset(user)
    client.force_login(user)

    def fail_open_stream(_key):
        raise storage.StorageUnavailableError("minio endpoint and bucket secret")

    monkeypatch.setattr(streaming.storage, "open_stream", fail_open_stream)

    response = client.get(f"/api/files/{asset.id}/download/", HTTP_HOST="localhost")

    assert response.status_code == 503
    assert response.json() == {"detail": "File storage is temporarily unavailable."}
    assert "minio endpoint" not in response.content.decode("utf-8").lower()
