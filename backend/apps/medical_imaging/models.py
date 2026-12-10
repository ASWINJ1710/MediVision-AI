
from django.db import models


class MedicalImagingAnalysis(models.Model):

    class Feature(models.TextChoices):
        CHEST_XRAY = "chest_xray", "Chest X-ray Abnormality Classification"
        BRAIN_TUMOR = "brain_tumor", "Brain Tumor Segmentation"
        BONE_FRACTURE = "bone_fracture", "Bone Fracture Detection"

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

    image = models.ImageField(
        upload_to="medical_imaging/images/%Y/%m/%d/"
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
        verbose_name = "Medical Imaging Analysis"
        verbose_name_plural = "Medical Imaging Analyses"

    def __str__(self):
        return f"{self.get_feature_display()} - {self.status}"
