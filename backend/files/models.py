from uuid import uuid4

from django.conf import settings
from django.db import models


class FileAsset(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="files",
        on_delete=models.CASCADE,
    )
    original_filename = models.CharField(max_length=255)
    current_storage_key = models.CharField(max_length=512)
    current_mime_type = models.CharField(max_length=100)
    current_size = models.PositiveBigIntegerField()
    current_version_number = models.PositiveIntegerField(default=1)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(blank=True, null=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="deleted_files",
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )

    class Meta:
        indexes = [
            models.Index(
                fields=["user", "is_deleted", "uploaded_at"],
                name="files_asset_user_del_up_idx",
            ),
        ]
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.original_filename


class FileVersion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    file = models.ForeignKey(
        FileAsset,
        related_name="versions",
        on_delete=models.CASCADE,
    )
    version_number = models.PositiveIntegerField()
    storage_key = models.CharField(max_length=512, unique=True)
    mime_type = models.CharField(max_length=100)
    size = models.PositiveBigIntegerField()
    original_filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    checksum_sha256 = models.CharField(max_length=64)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["file", "version_number"],
                name="unique_file_version_number",
            ),
        ]
        indexes = [
            models.Index(
                fields=["file", "version_number"],
                name="files_ver_file_num_idx",
            ),
        ]
        ordering = ["-version_number"]

    def __str__(self):
        return f"{self.file_id} v{self.version_number}"
