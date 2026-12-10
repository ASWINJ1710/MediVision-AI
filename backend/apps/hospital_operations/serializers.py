
from pathlib import Path

from rest_framework import serializers

from .models import HospitalOperationsAnalysis


class HospitalOperationsAnalysisSerializer(serializers.ModelSerializer):

    feature_display = serializers.CharField(
        source="get_feature_display",
        read_only=True,
    )

    MAX_VIDEO_SIZE = 500 * 1024 * 1024

    ALLOWED_VIDEO_EXTENSIONS = {
        ".mp4",
        ".mov",
        ".avi",
        ".mkv",
        ".webm",
    }

    class Meta:
        model = HospitalOperationsAnalysis

        fields = [
            "id",
            "feature",
            "feature_display",
            "video",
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

    def validate_video(self, value):

        extension = Path(value.name).suffix.lower()

        if extension not in self.ALLOWED_VIDEO_EXTENSIONS:
            raise serializers.ValidationError(
                "Unsupported video format. "
                "Allowed formats: MP4, MOV, AVI, MKV and WEBM."
            )

        if value.size > self.MAX_VIDEO_SIZE:
            raise serializers.ValidationError(
                "Video size cannot exceed 500 MB."
            )

        return value
