from uuid import UUID

from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from files.models import FileAsset


def active_files_for_user(user):
    return FileAsset.objects.filter(user=user, is_deleted=False).order_by("-uploaded_at")


def get_owned_active_file_or_404(user, file_id):
    try:
        parsed_file_id = UUID(str(file_id))
    except (TypeError, ValueError) as exc:
        raise Http404("Not found.") from exc

    try:
        return get_object_or_404(active_files_for_user(user), id=parsed_file_id)
    except Http404 as exc:
        raise Http404("Not found.") from exc


def soft_delete_file(file_asset, deleted_by):
    file_asset.is_deleted = True
    file_asset.deleted_at = timezone.now()
    file_asset.deleted_by = deleted_by
    file_asset.save(
        update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"],
    )
    return file_asset
