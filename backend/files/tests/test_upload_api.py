import json

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from files.models import FileAsset, FileVersion
from files.services import storage
from files.services import uploads as upload_service
from files import views as file_views


pytestmark = pytest.mark.django_db


PDF_CONTENT = b"%PDF-1.7\npdf-body"


def create_user(email="person@example.com"):
    return get_user_model().objects.create_user(
        email=email,
        password="strong-passphrase-123",
    )


def make_pdf(name="report.pdf"):
    return SimpleUploadedFile(name, PDF_CONTENT, content_type="application/pdf")


def install_successful_storage(monkeypatch):
    calls = []

    def fake_upload_fileobj(fileobj, key, *, content_type=None, metadata=None):
        calls.append(
            {
                "key": key,
                "content": fileobj.read(),
                "content_type": content_type,
                "metadata": metadata,
            }
        )
        return key

    monkeypatch.setattr(upload_service.storage, "upload_fileobj", fake_upload_fileobj)
    return calls


def test_anonymous_upload_returns_401_and_creates_no_rows(client):
    response = client.post(
        "/api/files/",
        {"file": make_pdf()},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Authentication credentials were not provided.",
    }
    assert FileAsset.objects.count() == 0
    assert FileVersion.objects.count() == 0


def test_authenticated_upload_creates_asset_version_and_storage_object(
    client,
    monkeypatch,
):
    user = create_user()
    client.force_login(user)
    storage_calls = install_successful_storage(monkeypatch)
    invalidated_user_ids = []
    monkeypatch.setattr(
        file_views,
        "invalidate_file_list_cache",
        lambda user_id: invalidated_user_ids.append(user_id),
    )

    response = client.post(
        "/api/files/",
        {"file": make_pdf()},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 201
    assert FileAsset.objects.count() == 1
    assert FileVersion.objects.count() == 1

    asset = FileAsset.objects.get()
    version = FileVersion.objects.get()

    assert asset.user == user
    assert asset.original_filename == "report.pdf"
    assert asset.current_version_number == 1
    assert asset.current_storage_key == version.storage_key
    assert asset.current_mime_type == "application/pdf"
    assert asset.current_size == len(PDF_CONTENT)
    assert version.file == asset
    assert version.version_number == 1
    assert version.mime_type == asset.current_mime_type
    assert version.size == asset.current_size
    assert len(version.checksum_sha256) == 64

    assert len(storage_calls) == 1
    storage_call = storage_calls[0]
    assert storage_call["content"] == PDF_CONTENT
    assert storage_call["content_type"] == "application/pdf"
    assert storage_call["metadata"] == {
        "file_id": str(asset.id),
        "version_id": str(version.id),
        "checksum_sha256": version.checksum_sha256,
    }
    assert storage_call["key"] == version.storage_key
    assert storage_call["key"].startswith(f"files/{asset.id}/versions/{version.id}/")
    assert "report.pdf" not in storage_call["key"]

    data = response.json()
    assert data["id"] == str(asset.id)
    assert data["original_filename"] == "report.pdf"
    assert data["mime_type"] == "application/pdf"
    assert data["size"] == len(PDF_CONTENT)
    assert data["current_version_number"] == 1
    assert data["version"]["id"] == str(version.id)
    assert data["version"]["version_number"] == 1
    assert data["version"]["checksum_sha256"] == version.checksum_sha256

    serialized_response = json.dumps(data)
    assert "storage_key" not in serialized_response
    assert version.storage_key not in serialized_response
    assert "minio" not in serialized_response.lower()
    assert invalidated_user_ids == [user.id]


def test_invalid_upload_returns_400_and_does_not_call_storage(
    client,
    monkeypatch,
):
    user = create_user()
    client.force_login(user)

    def fail_if_called(*args, **kwargs):
        raise AssertionError("storage must not be called for invalid files")

    monkeypatch.setattr(upload_service.storage, "upload_fileobj", fail_if_called)

    response = client.post(
        "/api/files/",
        {
            "file": SimpleUploadedFile(
                "image.png",
                b"not a png",
                content_type="image/png",
            )
        },
        HTTP_HOST="localhost",
    )

    assert response.status_code == 400
    assert "file" in response.json()["errors"]
    assert FileAsset.objects.count() == 0
    assert FileVersion.objects.count() == 0


def test_storage_failure_creates_no_database_rows(client, monkeypatch):
    user = create_user()
    client.force_login(user)

    def fail_upload(*args, **kwargs):
        raise storage.StorageUnavailableError("simulated outage")

    monkeypatch.setattr(upload_service.storage, "upload_fileobj", fail_upload)

    response = client.post(
        "/api/files/",
        {"file": make_pdf()},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Upload failed. Please try again."}
    assert FileAsset.objects.count() == 0
    assert FileVersion.objects.count() == 0


def test_database_failure_after_upload_deletes_storage_object(client, monkeypatch):
    user = create_user()
    client.force_login(user)
    install_successful_storage(monkeypatch)
    deleted_keys = []

    class FailingFileVersion:
        class objects:
            @staticmethod
            def create(**kwargs):
                raise RuntimeError("simulated database failure")

    def fake_delete_object(key):
        deleted_keys.append(key)

    monkeypatch.setattr(upload_service, "FileVersion", FailingFileVersion)
    monkeypatch.setattr(upload_service.storage, "delete_object", fake_delete_object)

    response = client.post(
        "/api/files/",
        {"file": make_pdf()},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Upload failed. Please try again."}
    assert len(deleted_keys) == 1
    assert FileAsset.objects.count() == 0
    assert FileVersion.objects.count() == 0


def test_cleanup_failure_after_database_error_still_returns_generic_500(
    client,
    monkeypatch,
):
    user = create_user()
    client.force_login(user)
    install_successful_storage(monkeypatch)
    delete_attempts = []

    class FailingFileVersion:
        class objects:
            @staticmethod
            def create(**kwargs):
                raise RuntimeError("simulated database failure")

    def fail_delete_object(key):
        delete_attempts.append(key)
        raise RuntimeError("cleanup failed")

    monkeypatch.setattr(upload_service, "FileVersion", FailingFileVersion)
    monkeypatch.setattr(upload_service.storage, "delete_object", fail_delete_object)

    response = client.post(
        "/api/files/",
        {"file": make_pdf()},
        HTTP_HOST="localhost",
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Upload failed. Please try again."}
    assert len(delete_attempts) == 1
    assert FileAsset.objects.count() == 0
    assert FileVersion.objects.count() == 0
