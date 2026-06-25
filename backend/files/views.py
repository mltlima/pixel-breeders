import logging

from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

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
from files.services.streaming import (
    SUPPORTED_PREVIEW_MIME_TYPES,
    build_streaming_file_response,
    open_current_file_stream,
)
from files.services.uploads import UploadCreateError, create_initial_file_upload


logger = logging.getLogger(__name__)

AUTHENTICATION_REQUIRED_ERROR = "Authentication credentials were not provided."
NOT_FOUND_ERROR = "Not found."
UPLOAD_FAILED_ERROR = "Upload failed. Please try again."
PREVIEW_UNSUPPORTED_ERROR = "Preview is not supported for this file type."
STORAGE_UNAVAILABLE_ERROR = "File storage is temporarily unavailable."


class FileCollectionView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        if not request.user.is_authenticated:
            return _authentication_required_response()

        files = active_files_for_user(request.user)
        return Response(FileAssetMetadataSerializer(files, many=True).data)

    def post(self, request):
        if not request.user.is_authenticated:
            return _authentication_required_response()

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

        return Response(
            FileAssetSerializer(file_asset).data,
            status=status.HTTP_201_CREATED,
        )


class FileDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, file_id):
        if not request.user.is_authenticated:
            return _authentication_required_response()

        file_asset = get_owned_active_file_or_404(request.user, file_id)
        return Response(FileAssetMetadataSerializer(file_asset).data)

    def delete(self, request, file_id):
        if not request.user.is_authenticated:
            return _authentication_required_response()

        file_asset = get_owned_active_file_or_404(request.user, file_id)
        soft_delete_file(file_asset, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FileDownloadView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, file_id):
        if not request.user.is_authenticated:
            return _authentication_required_response()

        file_asset = get_owned_active_file_or_404(request.user, file_id)
        return _stream_file_response(file_asset, disposition="attachment")


class FilePreviewView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, file_id):
        if not request.user.is_authenticated:
            return _authentication_required_response()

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


def _authentication_required_response():
    return Response(
        {"detail": AUTHENTICATION_REQUIRED_ERROR},
        status=status.HTTP_401_UNAUTHORIZED,
    )


def _not_found_response():
    return Response(
        {"detail": NOT_FOUND_ERROR},
        status=status.HTTP_404_NOT_FOUND,
    )
