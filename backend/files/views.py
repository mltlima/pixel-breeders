import logging
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from files.authentication import SessionAuthentication401
from files.serializers import (
    FileAssetMetadataSerializer,
    FileAssetSerializer,
    FileUploadSerializer,
)
from files.services import storage
from files.services.assets import (
    active_files_for_user,
    get_owned_active_file_or_404,
    soft_delete_file,
)
from files.services.expiring_links import (
    create_download_link_token,
    resolve_download_link_token,
)
from files.services.metadata_cache import (
    get_cached_file_list,
    invalidate_file_list_cache,
    set_cached_file_list,
)
from files.services.streaming import (
    SUPPORTED_PREVIEW_MIME_TYPES,
    build_streaming_file_response,
    open_current_file_stream,
)
from files.services.uploads import UploadCreateError, create_initial_file_upload


logger = logging.getLogger(__name__)

NOT_FOUND_ERROR = "Not found."
UPLOAD_FAILED_ERROR = "Upload failed. Please try again."
PREVIEW_UNSUPPORTED_ERROR = "Preview is not supported for this file type."
STORAGE_UNAVAILABLE_ERROR = "File storage is temporarily unavailable."


class AuthenticatedFileAPIView(APIView):
    authentication_classes = [SessionAuthentication401]
    permission_classes = [IsAuthenticated]


class FileCollectionView(AuthenticatedFileAPIView):
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        cached_files = get_cached_file_list(request.user.id)

        if cached_files is not None:
            return Response(cached_files)

        files = active_files_for_user(request.user)
        data = _serialize_file_metadata(files)
        set_cached_file_list(request.user.id, data)
        return Response(data)

    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            file_asset = create_initial_file_upload(
                request.user,
                serializer.validated_data["file"],
                serializer.validated_data["validated_upload"],
            )
        except UploadCreateError:
            return Response(
                {"detail": UPLOAD_FAILED_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        invalidate_file_list_cache(request.user.id)
        return Response(
            FileAssetSerializer(file_asset).data,
            status=status.HTTP_201_CREATED,
        )


class FileDetailView(AuthenticatedFileAPIView):
    def get(self, request, file_id):
        file_asset = get_owned_active_file_or_404(request.user, file_id)
        return Response(FileAssetMetadataSerializer(file_asset).data)

    def delete(self, request, file_id):
        file_asset = get_owned_active_file_or_404(request.user, file_id)
        soft_delete_file(file_asset, request.user)
        invalidate_file_list_cache(request.user.id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileDownloadView(AuthenticatedFileAPIView):
    def get(self, request, file_id):
        file_asset = get_owned_active_file_or_404(request.user, file_id)
        return _stream_file_response(file_asset, disposition="attachment")


class FileExpiringDownloadLinkView(AuthenticatedFileAPIView):
    def post(self, request, file_id):
        file_asset = get_owned_active_file_or_404(request.user, file_id)
        ttl_seconds = settings.EXPIRING_DOWNLOAD_LINK_TTL_SECONDS
        token = create_download_link_token(
            file_id=file_asset.id,
            user_id=request.user.id,
        )
        base_url = request.build_absolute_uri(request.path)
        expires_at = timezone.now() + timedelta(seconds=ttl_seconds)

        return Response(
            {
                "url": f"{base_url}?{urlencode({'token': token})}",
                "expires_at": expires_at.isoformat(),
                "expires_in_seconds": ttl_seconds,
            }
        )

    def get(self, request, file_id):
        payload = resolve_download_link_token(request.query_params.get("token", ""))

        if not payload:
            return _not_found_response()

        if payload["file_id"] != str(file_id) or payload["user_id"] != str(request.user.id):
            return _not_found_response()

        file_asset = get_owned_active_file_or_404(request.user, file_id)
        return _stream_file_response(file_asset, disposition="attachment")


class FilePreviewView(AuthenticatedFileAPIView):
    def get(self, request, file_id):
        file_asset = get_owned_active_file_or_404(request.user, file_id)

        if file_asset.current_mime_type not in SUPPORTED_PREVIEW_MIME_TYPES:
            return Response(
                {"detail": PREVIEW_UNSUPPORTED_ERROR},
                status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            )

        return _stream_file_response(file_asset, disposition="inline")


def _stream_file_response(file_asset, *, disposition):
    try:
        storage_stream = open_current_file_stream(file_asset)
    except storage.StorageObjectNotFound:
        logger.warning("Stored object was not found for file asset %s.", file_asset.id)
        return _not_found_response()
    except (
        storage.StorageBucketAccessError,
        storage.StorageUnavailableError,
        storage.StorageServiceError,
    ):
        logger.exception("Storage stream failed for file asset %s.", file_asset.id)
        return Response(
            {"detail": STORAGE_UNAVAILABLE_ERROR},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return build_streaming_file_response(file_asset, storage_stream, disposition)


def _not_found_response():
    return Response(
        {"detail": NOT_FOUND_ERROR},
        status=status.HTTP_404_NOT_FOUND,
    )


def _serialize_file_metadata(files):
    return [dict(item) for item in FileAssetMetadataSerializer(files, many=True).data]
