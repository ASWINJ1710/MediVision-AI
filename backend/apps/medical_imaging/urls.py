from django.urls import path

from .views import (
    MedicalImagingAnalysisListCreateView,
    ChestXrayPredictionView,
    BrainTumorSegmentationView,
    BoneFractureDetectionView,
)

app_name = "medical_imaging"

urlpatterns = [
    path(
        "analyses/",
        MedicalImagingAnalysisListCreateView.as_view(),
        name="analysis-list-create",
    ),
    path(
        "chest-xray/predict/",
        ChestXrayPredictionView.as_view(),
        name="chest-xray-predict",
    ),
    path(
        "brain-tumor/segment/",
        BrainTumorSegmentationView.as_view(),
        name="brain-tumor-segment",
    ),
    path(
        "bone-fracture/detect/",
        BoneFractureDetectionView.as_view(),
        name="bone-fracture-detect",
    ),
]
