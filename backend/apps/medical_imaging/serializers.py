\
from pathlib import Path

from rest_framework import serializers

from .models import MedicalImagingAnalysis


class MedicalImagingAnalysisSerializer(serializers.ModelSerializer):

    feature_display = serializers.CharField(
        source="get_feature_display",
        read_only=True,
    )

    MAX_IMAGE_SIZE = 20 * 1024 * 1024

    ALLOWED_IMAGE_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".tif",
        ".tiff",
    }

    class Meta:
        model = MedicalImagingAnalysis
        fields = [
            "id",
            "feature",
            "feature_display",
            "image",
            "status",
            "result",
            "error_message",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "status",
            "result",
            "error_message",
            "created_at",
            "updated_at",
        ]

    def validate_image(self, value):

        extension = Path(value.name).suffix.lower()

        if extension not in self.ALLOWED_IMAGE_EXTENSIONS:
            raise serializers.ValidationError(
                "Unsupported image format. "
                "Allowed formats: JPG, JPEG, PNG and TIFF."
            )

        if value.size > self.MAX_IMAGE_SIZE:
            raise serializers.ValidationError(
                "Image size cannot exceed 20 MB."
            )

        return value
