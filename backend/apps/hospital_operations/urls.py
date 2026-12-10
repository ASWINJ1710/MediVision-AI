
from django.urls import path

from .views import HospitalOperationsAnalysisListCreateView


app_name = "hospital_operations"

urlpatterns = [
    path(
        "analyses/",
        HospitalOperationsAnalysisListCreateView.as_view(),
        name="analysis-list-create",
    ),
]
