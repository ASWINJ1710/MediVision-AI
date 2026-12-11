
from django.urls import path

from .views import (
    HospitalOperationsAnalysisListCreateView,
    HospitalOperationsLiveFrameView,
)


app_name = "hospital_operations"

urlpatterns = [
    path(
        "analyses/",
        HospitalOperationsAnalysisListCreateView.as_view(),
        name="analysis-list-create",
    ),
    path(
        "analyses/<int:pk>/live-frame/",
        HospitalOperationsLiveFrameView.as_view(),
        name="analysis-live-frame",
    ),
]
