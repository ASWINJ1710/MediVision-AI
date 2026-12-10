
from django.db import models


class HospitalOperationsAnalysis(models.Model):

    class Feature(models.TextChoices):
        CROWD_QUEUE = "crowd_queue", "Crowd and Queue Management"
        FIRE_SMOKE = "fire_smoke", "Fire and Smoke Detection"
        RESTRICTED_INTRUSION = (
            "restricted_intrusion",
            "Restricted-Area Intrusion Detection",
        )

    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    feature = models.CharField(
        max_length=30,
        choices=Feature.choices,
    )

    video = models.FileField(
        upload_to="hospital_operations/videos/%Y/%m/%d/"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED,
    )

    result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Hospital Operations Analysis"
        verbose_name_plural = "Hospital Operations Analyses"

    def __str__(self):
        return f"{self.get_feature_display()} - {self.status}"
