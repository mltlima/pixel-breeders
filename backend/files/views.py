from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from files.serializers import FileAssetSerializer, FileUploadSerializer
from files.services.uploads import UploadCreateError, create_initial_file_upload


AUTHENTICATION_REQUIRED_ERROR = "Authentication credentials were not provided."
UPLOAD_FAILED_ERROR = "Upload failed. Please try again."


class FileCollectionView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        if not request.user.is_authenticated:
            return Response(
                {"detail": AUTHENTICATION_REQUIRED_ERROR},
                status=status.HTTP_401_UNAUTHORIZED,
            )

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
