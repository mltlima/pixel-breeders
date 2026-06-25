from rest_framework import serializers

from files.models import FileAsset, FileVersion
from files.validators import validate_uploaded_file


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, value):
        self._validated_upload = validate_uploaded_file(value)
        return value

    def validate(self, attrs):
        attrs["validated_upload"] = self._validated_upload
        return attrs


class FileVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileVersion
        fields = (
            "id",
            "version_number",
            "mime_type",
            "size",
            "uploaded_at",
            "checksum_sha256",
        )
        read_only_fields = fields


class FileAssetMetadataSerializer(serializers.ModelSerializer):
    mime_type = serializers.CharField(source="current_mime_type")
    size = serializers.IntegerField(source="current_size")

    class Meta:
        model = FileAsset
        fields = (
            "id",
            "original_filename",
            "mime_type",
            "size",
            "current_version_number",
            "uploaded_at",
            "updated_at",
        )
        read_only_fields = fields


class FileAssetSerializer(serializers.ModelSerializer):
    mime_type = serializers.CharField(source="current_mime_type")
    size = serializers.IntegerField(source="current_size")
    version = serializers.SerializerMethodField()

    class Meta:
        model = FileAsset
        fields = (
            "id",
            "original_filename",
            "mime_type",
            "size",
            "current_version_number",
            "uploaded_at",
            "updated_at",
            "version",
        )
        read_only_fields = fields

    def get_version(self, obj):
        version = getattr(obj, "created_version", None)

        if version is None:
            version = obj.versions.get(version_number=obj.current_version_number)

        return FileVersionSerializer(version).data
