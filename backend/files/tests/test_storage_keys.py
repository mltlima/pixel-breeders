import re
from uuid import UUID

import pytest

from files.services.storage import generate_storage_key


def test_generate_storage_key_uses_uuid_based_path():
    file_id = UUID("11111111-1111-4111-8111-111111111111")
    version_id = UUID("22222222-2222-4222-8222-222222222222")

    key = generate_storage_key(
        file_id=file_id,
        version_id=version_id,
        extension="PDF",
    )

    assert re.fullmatch(
        (
            r"files/11111111-1111-4111-8111-111111111111/"
            r"versions/22222222-2222-4222-8222-222222222222/"
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-"
            r"[0-9a-f]{4}-[0-9a-f]{12}\.pdf"
        ),
        key,
    )


def test_generate_storage_key_can_generate_file_and_version_ids():
    key = generate_storage_key(extension="txt")
    parts = key.split("/")

    assert parts[0] == "files"
    UUID(parts[1])
    assert parts[2] == "versions"
    UUID(parts[3])
    UUID(parts[4].removesuffix(".txt"))


def test_generate_storage_key_without_extension_uses_plain_object_uuid():
    key = generate_storage_key()
    object_name = key.split("/")[-1]

    UUID(object_name)
    assert "." not in object_name


@pytest.mark.parametrize(
    ("extension", "expected_suffix"),
    [
        ("jpg", ".jpg"),
        (".JPG", ".jpg"),
        ("Pdf", ".pdf"),
        ("txt", ".txt"),
    ],
)
def test_generate_storage_key_normalizes_safe_extensions(extension, expected_suffix):
    assert generate_storage_key(extension=extension).endswith(expected_suffix)


@pytest.mark.parametrize(
    "extension",
    [
        "",
        "   ",
        "../pdf",
        "..pdf",
        "invoice.pdf",
        "png/file",
        r"png\file",
        "tar.gz",
        "a" * 17,
    ],
)
def test_generate_storage_key_rejects_unsafe_extensions(extension):
    with pytest.raises(ValueError):
        generate_storage_key(extension=extension)


def test_generate_storage_key_does_not_include_original_filename_like_values():
    key = generate_storage_key(extension="pdf")

    assert "invoice" not in key
    assert "person@example.com" not in key
    assert "user-" not in key
