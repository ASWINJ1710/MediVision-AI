
from django.db import models


class PatientSafetyAnalysis(models.Model):

    class Feature(models.TextChoices):
        FALL_DETECTION = "fall_detection", "Patient Fall Detection"
        BED_OCCUPANCY = "bed_occupancy", "Bed Occupancy Monitoring"
        ACTIVITY_MONITORING = "activity_monitoring", "Patient Activity Monitoring"
        WANDERING_DETECTION = "wandering_detection", "Patient Wandering Detection"
        POSTURE_ANALYSIS = "posture_analysis", "Patient Posture and Movement Analysis"

    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    feature = models.CharField(
        max_length=40,
        choices=Feature.choices,
    )

    video = models.FileField(
        upload_to="patient_safety/videos/%Y/%m/%d/",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED,
    )

    result = models.JSONField(
        default=dict,
        blank=True,
    )

    error_message = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Patient Safety Analysis"
        verbose_name_plural = "Patient Safety Analyses"

    def __str__(self):
        return f"{self.get_feature_display()} - {self.status}"
