
"""REST API views for Patient Safety Intelligence."""

from dataclasses import asdict
from pathlib import Path
import time

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.http import FileResponse, Http404, StreamingHttpResponse

from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .fall_service import DEFAULT_CONFIG, PlaybackState, fall_runtime
from .models import PatientSafetyAnalysis
from .serializers import PatientSafetyAnalysisSerializer


class PatientSafetyAnalysisListCreateView(generics.ListCreateAPIView):
    queryset = PatientSafetyAnalysis.objects.all()
    serializer_class = PatientSafetyAnalysisSerializer


# ==========================================================
# FALL DETECTION
# ==========================================================

class FallUploadView(APIView):
    """Upload a video for fall detection."""

    def post(self, request):
        video_file = request.FILES.get("video")

        if video_file is None:
            return Response(
                {"detail": "No video file provided under 'video' field."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = PatientSafetyAnalysisSerializer(
            data={
                "feature": PatientSafetyAnalysis.Feature.FALL_DETECTION,
                "video": video_file,
            }
        )
        serializer.is_valid(raise_exception=True)
        analysis = serializer.save()

        fall_runtime.ensure_worker_started()

        with fall_runtime.lock:
            processor = fall_runtime.get_processor()

            try:
                meta = processor.load_video(
                    analysis.video.path,
                    save_annotated_video=True,
                )
            except ValueError as exc:
                analysis.status = PatientSafetyAnalysis.Status.FAILED
                analysis.error_message = str(exc)
                analysis.save(
                    update_fields=["status", "error_message", "updated_at"]
                )
                return Response(
                    {"detail": str(exc)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            fall_runtime.current_analysis_id = analysis.id
            fall_runtime.latest_frame_index = 0
            fall_runtime.latest_timestamp_sec = 0.0
            fall_runtime.latest_assessments = []
            fall_runtime.latest_alert = (
                processor.alert_service.evaluate_frame_alert([])
            )
            fall_runtime.render_preview_frame()

            return Response(
                {
                    "analysis_id": analysis.id,
                    "metadata": {
                        "filename": meta.path.name,
                        "width": meta.width,
                        "height": meta.height,
                        "fps": meta.fps,
                        "frame_count": meta.frame_count,
                        "duration_sec": meta.duration_sec,
                        "codec": meta.codec,
                    },
                },
                status=status.HTTP_201_CREATED,
            )


class FallControlView(APIView):
    """Control fall-detection video playback."""

    def post(self, request, action: str):
        if action not in ("play", "pause", "stop", "restart"):
            return Response(
                {"detail": "Invalid action."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        fall_runtime.ensure_worker_started()

        with fall_runtime.lock:
            processor = fall_runtime.get_processor()

            if processor.stream.metadata is None:
                return Response(
                    {"detail": "No video loaded. Upload an MP4 first."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if action == "play":
                processor.play()
                fall_runtime.sync_analysis_to_db(completed=False)

            elif action == "pause":
                processor.pause()
                fall_runtime.sync_analysis_to_db(completed=False)

            elif action == "stop":
                processor.stop()
                fall_runtime.latest_frame_index = 0
                fall_runtime.latest_timestamp_sec = 0.0
                fall_runtime.latest_assessments = []
                fall_runtime.render_preview_frame()
                fall_runtime.sync_analysis_to_db(completed=False)

            elif action == "restart":
                processor.restart()
                fall_runtime.sync_analysis_to_db(completed=False)

            return Response({"state": processor.stream.state.value})


class FallSpeedView(APIView):
    """Adjust fall-detection playback speed."""

    def post(self, request):
        try:
            speed = float(request.data.get("speed", 1.0))
        except (TypeError, ValueError):
            return Response(
                {"detail": "Invalid speed value."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with fall_runtime.lock:
            new_speed = fall_runtime.get_processor().set_speed(speed)
            return Response({"speed": new_speed})


class FallStatusView(APIView):
    """Return fall-detection status and analytics."""

    def get(self, request):
        with fall_runtime.lock:
            if not fall_runtime.has_processor:
                return Response(
                    {
                        "analysis_id": None,
                        "stream_state": "stopped",
                        "speed": 1.0,
                        "frame_index": 0,
                        "timestamp_sec": 0.0,
                        "metadata": None,
                        "alert_status": fall_runtime.latest_alert,
                        "assessments": [],
                        "zones": [],
                        "zone_profile": "default",
                        "events": [],
                        "analytics": {
                            "total_videos_processed": 0,
                            "total_people_detected": 0,
                            "total_possible_falls": 0,
                            "total_confirmed_falls": 0,
                            "processing_fps": 0.0,
                        },
                        "has_annotated_video": False,
                    }
                )

            processor = fall_runtime.get_processor()
            meta = processor.stream.metadata

            events = [
                {
                    **asdict(event),
                    "snapshot_url": (
                        f"/api/v1/patient-safety/fall-detection/snapshots/"
                        f"{Path(event.snapshot_path).name}"
                        if event.snapshot_path
                        else None
                    ),
                }
                for event in reversed(processor.event_manager.events[-50:])
            ]

            zones = [
                asdict(zone)
                for zone in processor.zone_manager.profile.zones
            ]

            return Response(
                {
                    "analysis_id": fall_runtime.current_analysis_id,
                    "stream_state": processor.stream.state.value,
                    "speed": processor.stream.speed,
                    "frame_index": fall_runtime.latest_frame_index,
                    "timestamp_sec": fall_runtime.latest_timestamp_sec,
                    "metadata": {
                        "filename": meta.path.name,
                        "width": meta.width,
                        "height": meta.height,
                        "fps": meta.fps,
                        "frame_count": meta.frame_count,
                        "duration_sec": meta.duration_sec,
                    } if meta else None,
                    "alert_status": fall_runtime.latest_alert,
                    "assessments": fall_runtime.latest_assessments,
                    "zones": zones,
                    "zone_profile": (
                        processor.zone_manager.profile.profile_name
                    ),
                    "events": events,
                    "analytics": processor.get_analytics(),
                    "has_annotated_video": bool(
                        processor.output_video_path
                        and processor.output_video_path.exists()
                    ),
                }
            )


class FallStreamView(APIView):
    """MJPEG live stream endpoint."""

    permission_classes = [AllowAny]

    def get(self, request):
        def frame_generator():
            while True:
                with fall_runtime.lock:
                    jpeg = fall_runtime.latest_jpeg

                if jpeg is not None:
                    yield (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n\r\n"
                        + jpeg
                        + b"\r\n"
                    )

                time.sleep(0.04)

        return StreamingHttpResponse(
            frame_generator(),
            content_type="multipart/x-mixed-replace; boundary=frame",
        )


class FallZoneView(APIView):
    """Add or update a bed or floor zone."""

    def post(self, request):
        try:
            name = str(request.data["name"]).strip()
            zone_type = str(request.data["zone_type"])
            x1 = float(request.data["x1"])
            y1 = float(request.data["y1"])
            x2 = float(request.data["x2"])
            y2 = float(request.data["y2"])
        except (KeyError, TypeError, ValueError):
            return Response(
                {"detail": "Invalid zone payload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if zone_type not in ("bed", "floor") or not name:
            return Response(
                {"detail": "Invalid zone_type or name."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with fall_runtime.lock:
            processor = fall_runtime.get_processor()
            region = processor.zone_manager.add_box_zone(
                name=name,
                zone_type=zone_type,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
            )

            if processor.stream.state != PlaybackState.PLAYING:
                fall_runtime.render_preview_frame()

            return Response({"zone": asdict(region)})


class FallZoneClearView(APIView):
    def post(self, request):
        with fall_runtime.lock:
            processor = fall_runtime.get_processor()
            processor.zone_manager.clear()

            if processor.stream.state != PlaybackState.PLAYING:
                fall_runtime.render_preview_frame()

            return Response({"message": "Zones cleared."})


class FallZoneSaveView(APIView):
    def post(self, request):
        profile_name = str(
            request.data.get("profile_name", "")
        ).strip()

        if not profile_name:
            return Response(
                {"detail": "profile_name required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with fall_runtime.lock:
            saved_path = (
                fall_runtime.get_processor()
                .zone_manager.save_profile(profile_name)
            )

            return Response(
                {
                    "profile_name": profile_name,
                    "path": str(saved_path),
                }
            )


class FallZoneLoadView(APIView):
    def post(self, request):
        profile_name = str(
            request.data.get("profile_name", "")
        ).strip()

        if not profile_name:
            return Response(
                {"detail": "profile_name required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with fall_runtime.lock:
            processor = fall_runtime.get_processor()
            profile = processor.zone_manager.load_profile(profile_name)

            if profile is None:
                return Response(
                    {
                        "detail": (
                            f"Zone profile '{profile_name}' not found."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            if processor.stream.state != PlaybackState.PLAYING:
                fall_runtime.render_preview_frame()

            return Response(
                {
                    "profile_name": profile.profile_name,
                    "zones": [
                        asdict(zone) for zone in profile.zones
                    ],
                }
            )


class FallExportCSVView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        with fall_runtime.lock:
            csv_path = fall_runtime.get_processor().export_csv()

        return FileResponse(
            open(csv_path, "rb"),
            as_attachment=True,
            filename=csv_path.name,
        )


class FallExportVideoView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        with fall_runtime.lock:
            processor = fall_runtime.get_processor()
            output_path = processor.output_video_path

            if output_path is None or not output_path.exists():
                raise Http404("No annotated MP4 video available yet.")

            if processor.stream.state == PlaybackState.ENDED:
                processor._close_writer()

        return FileResponse(
            open(output_path, "rb"),
            as_attachment=True,
            filename=output_path.name,
        )


class FallSnapshotView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, filename: str):
        safe_path = (
            DEFAULT_CONFIG.paths.output_snapshots_dir
            / Path(filename).name
        ).resolve()

        if not safe_path.exists():
            raise Http404("Snapshot not found.")

        return FileResponse(
            open(safe_path, "rb"),
            content_type="image/jpeg",
        )


# ==========================================================
# SHARED UPLOAD RESPONSE HELPER
# ==========================================================

def process_patient_safety_upload(
    request,
    feature,
    service_function,
    output_folder,
):
    video_file = request.FILES.get("video")

    if video_file is None:
        return Response(
            {"detail": "No video file provided."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = PatientSafetyAnalysisSerializer(
        data={
            "feature": feature,
            "video": video_file,
        }
    )
    serializer.is_valid(raise_exception=True)

    analysis = serializer.save(
        status=PatientSafetyAnalysis.Status.PROCESSING
    )

    try:
        output_path = (
            Path(settings.MEDIA_ROOT)
            / "patient_safety"
            / output_folder
            / f"analysis_{analysis.id}.mp4"
        )

        result = service_function(
            analysis.video.path,
            output_path,
        )

        relative_path = output_path.relative_to(
            settings.MEDIA_ROOT
        ).as_posix()

        result["annotated_video_url"] = (
            f"{settings.MEDIA_URL.rstrip('/')}/{relative_path}"
        )

        analysis.result = result
        analysis.status = PatientSafetyAnalysis.Status.COMPLETED
        analysis.error_message = ""

        analysis.save(
            update_fields=[
                "result",
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return Response(
            PatientSafetyAnalysisSerializer(analysis).data,
            status=status.HTTP_201_CREATED,
        )

    except Exception as exc:
        analysis.status = PatientSafetyAnalysis.Status.FAILED
        analysis.error_message = str(exc)

        analysis.save(
            update_fields=[
                "status",
                "error_message",
                "updated_at",
            ]
        )

        return Response(
            {
                "analysis_id": analysis.id,
                "status": analysis.status,
                "detail": str(exc),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


# ==========================================================
# BED OCCUPANCY
# ==========================================================

class BedOccupancyUploadView(APIView):
    """Upload and process a video for bed occupancy analysis."""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from .bed_occupancy_service import process_bed_occupancy_video

        return process_patient_safety_upload(
            request,
            PatientSafetyAnalysis.Feature.BED_OCCUPANCY,
            process_bed_occupancy_video,
            "bed_occupancy",
        )


class BedOccupancyDetailView(APIView):
    """Retrieve a bed occupancy analysis."""

    def get(self, request, analysis_id):
        analysis = get_object_or_404(
            PatientSafetyAnalysis,
            pk=analysis_id,
            feature=PatientSafetyAnalysis.Feature.BED_OCCUPANCY,
        )

        return Response(
            PatientSafetyAnalysisSerializer(analysis).data
        )


# ==========================================================
# ACTIVITY MONITORING
# ==========================================================

class ActivityMonitoringUploadView(APIView):
    """Upload and process a video for patient activity monitoring."""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from .activity_monitoring_service import (
            process_activity_monitoring_video,
        )

        return process_patient_safety_upload(
            request,
            PatientSafetyAnalysis.Feature.ACTIVITY_MONITORING,
            process_activity_monitoring_video,
            "activity_monitoring",
        )


# ==========================================================
# WANDERING DETECTION
# ==========================================================

class WanderingDetectionUploadView(APIView):
    """Upload and process a video for patient wandering detection."""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from .wandering_detection_service import (
            process_wandering_detection_video,
        )

        return process_patient_safety_upload(
            request,
            PatientSafetyAnalysis.Feature.WANDERING_DETECTION,
            process_wandering_detection_video,
            "wandering_detection",
        )
