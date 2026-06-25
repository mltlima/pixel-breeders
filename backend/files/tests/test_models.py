from uuid import UUID

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from files.models import FileAsset, FileVersion


pytestmark = pytest.mark.django_db


def create_user(email="person@example.com"):
    return get_user_model().objects.create_user(
        email=email,
        password="strong-passphrase-123",
    )


def create_file_asset(user):
    asset = FileAsset.objects.create(
        user=user,
        original_filename="report.pdf",
        current_storage_key="files/file-id/versions/version-id/object.pdf",
        current_mime_type="application/pdf",
        current_size=123,
        current_version_number=1,
    )
    version = FileVersion.objects.create(
        file=asset,
        version_number=1,
        storage_key=asset.current_storage_key,
        mime_type=asset.current_mime_type,
        size=asset.current_size,
        original_filename=asset.original_filename,
        checksum_sha256="a" * 64,
    )
    return asset, version


def test_file_asset_and_version_use_uuid_primary_keys():
    user = create_user()

    asset, version = create_file_asset(user)

    assert isinstance(asset.id, UUID)
    assert isinstance(version.id, UUID)
    assert asset.user == user
    assert version.file == asset


def test_file_version_relation_uses_versions_related_name():
    user = create_user()
    asset, version = create_file_asset(user)

    assert list(asset.versions.all()) == [version]


def test_file_version_number_is_unique_per_file():
    user = create_user()
    asset, _version = create_file_asset(user)

    with pytest.raises(IntegrityError), transaction.atomic():
        FileVersion.objects.create(
            file=asset,
            version_number=1,
            storage_key="files/file-id/versions/version-id/other-object.pdf",
            mime_type="application/pdf",
            size=456,
            original_filename="other.pdf",
            checksum_sha256="b" * 64,
        )


def test_file_asset_current_fields_match_first_version():
    user = create_user()
    asset, version = create_file_asset(user)

    assert asset.current_storage_key == version.storage_key
    assert asset.current_mime_type == version.mime_type
    assert asset.current_size == version.size
    assert asset.current_version_number == version.version_number
    assert asset.is_deleted is False
    assert asset.deleted_at is None
    assert asset.deleted_by is None
