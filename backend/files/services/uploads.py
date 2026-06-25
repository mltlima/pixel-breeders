import logging
from uuid import uuid4

from django.db import transaction

from files.models import FileAsset, FileVersion
from files.services import storage
from files.validators import reset_upload_stream


logger = logging.getLogger(__name__)


class UploadCreateError(Exception):
    pass


def create_initial_file_upload(user, uploaded_file, validated_upload):
    file_id = uuid4()
    version_id = uuid4()
    storage_key = storage.generate_storage_key(
        file_id=file_id,
        version_id=version_id,
        extension=validated_upload.extension,
    )

    try:
        reset_upload_stream(uploaded_file)
        storage.upload_fileobj(
            uploaded_file,
            storage_key,
            content_type=validated_upload.mime_type,
            metadata={
                "file_id": str(file_id),
                "version_id": str(version_id),
                "checksum_sha256": validated_upload.checksum_sha256,
            },
        )
    except Exception as exc:
        logger.exception("File storage upload failed.")
        raise UploadCreateError("Upload failed.") from exc

    try:
        with transaction.atomic():
            file_asset = FileAsset.objects.create(
                id=file_id,
                user=user,
                original_filename=validated_upload.original_filename,
                current_storage_key=storage_key,
                current_mime_type=validated_upload.mime_type,
                current_size=validated_upload.size,
                current_version_number=1,
            )
            file_version = FileVersion.objects.create(
                id=version_id,
                file=file_asset,
                version_number=1,
                storage_key=storage_key,
                mime_type=validated_upload.mime_type,
                size=validated_upload.size,
                original_filename=validated_upload.original_filename,
                checksum_sha256=validated_upload.checksum_sha256,
            )
    except Exception as exc:
        try:
            storage.delete_object(storage_key)
        except Exception:
            logger.exception("Uploaded object cleanup failed after database error.")

        logger.exception("File metadata persistence failed.")
        raise UploadCreateError("Upload failed.") from exc

    file_asset.created_version = file_version
    return file_asset
