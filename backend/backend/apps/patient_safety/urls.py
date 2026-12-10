
"""URL routing for Patient Safety Intelligence."""

from django.urls import path

from .views import (
    FallControlView,
    FallExportCSVView,
    FallExportVideoView,
    FallSnapshotView,
    FallSpeedView,
    FallStatusView,
    FallStreamView,
    FallUploadView,
    FallZoneClearView,
    FallZoneLoadView,
    FallZoneSaveView,
    FallZoneView,
    PatientSafetyAnalysisListCreateView,
    BedOccupancyUploadView,
    BedOccupancyDetailView,
    ActivityMonitoringUploadView,
    WanderingDetectionUploadView,
)

app_name = "patient_safety"

urlpatterns = [
    path(
        "analyses/",
        PatientSafetyAnalysisListCreateView.as_view(),
        name="analysis-list-create",
    ),

    # Patient Fall Detection
    path("fall-detection/upload/", FallUploadView.as_view(), name="fall-upload"),
    path("fall-detection/control/<str:action>/", FallControlView.as_view(), name="fall-control"),
    path("fall-detection/speed/", FallSpeedView.as_view(), name="fall-speed"),
    path("fall-detection/status/", FallStatusView.as_view(), name="fall-status"),
    path("fall-detection/stream/", FallStreamView.as_view(), name="fall-stream"),
    path("fall-detection/zones/", FallZoneView.as_view(), name="fall-zones"),
    path("fall-detection/zones/clear/", FallZoneClearView.as_view(), name="fall-zones-clear"),
    path("fall-detection/zones/save/", FallZoneSaveView.as_view(), name="fall-zones-save"),
    path("fall-detection/zones/load/", FallZoneLoadView.as_view(), name="fall-zones-load"),
    path("fall-detection/export/csv/", FallExportCSVView.as_view(), name="fall-export-csv"),
    path("fall-detection/export/video/", FallExportVideoView.as_view(), name="fall-export-video"),
    path("fall-detection/snapshots/<str:filename>/", FallSnapshotView.as_view(), name="fall-snapshot"),

    # Bed Occupancy Monitoring
    path(
        "bed-occupancy/upload/",
        BedOccupancyUploadView.as_view(),
        name="bed-occupancy-upload",
    ),
    path(
        "bed-occupancy/<int:analysis_id>/",
        BedOccupancyDetailView.as_view(),
        name="bed-occupancy-detail",
    ),

    # Patient Activity Monitoring
    path(
        "activity-monitoring/upload/",
        ActivityMonitoringUploadView.as_view(),
        name="activity-monitoring-upload",
    ),

    # Patient Wandering Detection
    path(
        "wandering-detection/upload/",
        WanderingDetectionUploadView.as_view(),
        name="wandering-detection-upload",
    ),
]
