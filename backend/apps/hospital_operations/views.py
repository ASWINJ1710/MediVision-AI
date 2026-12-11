
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404

from rest_framework import generics
from rest_framework.views import APIView

from .models import HospitalOperationsAnalysis
from .serializers import HospitalOperationsAnalysisSerializer
from .services.fire_smoke import process_fire_smoke_video


class HospitalOperationsAnalysisListCreateView(
    generics.ListCreateAPIView
):
    queryset = HospitalOperationsAnalysis.objects.all().order_by(
        "-created_at"
    )

    serializer_class = HospitalOperationsAnalysisSerializer

    def perform_create(self, serializer):

        feature = serializer.validated_data.get("feature")

        # -------------------------------------------------
        # FIRE AND SMOKE - DIRECT PROCESSING
        # -------------------------------------------------

        if feature == HospitalOperationsAnalysis.Feature.FIRE_SMOKE:

            analysis = serializer.save(
                status=HospitalOperationsAnalysis.Status.PROCESSING
            )

            try:

                result = process_fire_smoke_video(analysis)

                analysis.result = result
                analysis.status = (
                    HospitalOperationsAnalysis.Status.COMPLETED
                )
                analysis.error_message = ""

                analysis.save(
                    update_fields=[
                        "result",
                        "status",
                        "error_message",
                        "updated_at",
                    ]
                )

            except Exception as error:

                analysis.status = (
                    HospitalOperationsAnalysis.Status.FAILED
                )

                analysis.error_message = str(error)

                analysis.save(
                    update_fields=[
                        "status",
                        "error_message",
                        "updated_at",
                    ]
                )

        # -------------------------------------------------
        # CROWD AND QUEUE - EXISTING WORKFLOW PRESERVED
        # -------------------------------------------------

        elif feature == HospitalOperationsAnalysis.Feature.CROWD_QUEUE:

            serializer.save(
                status=HospitalOperationsAnalysis.Status.QUEUED
            )

        else:

            serializer.save()


class HospitalOperationsLiveFrameView(APIView):
    """
    Return the latest annotated frame for Crowd and Queue.
    """

    def get(self, request, pk):

        try:
            analysis = HospitalOperationsAnalysis.objects.get(
                pk=pk,
                feature=HospitalOperationsAnalysis.Feature.CROWD_QUEUE,
            )

        except HospitalOperationsAnalysis.DoesNotExist:
            raise Http404("Analysis not found.")

        if analysis.status not in [
            HospitalOperationsAnalysis.Status.PROCESSING,
            HospitalOperationsAnalysis.Status.COMPLETED,
        ]:
            raise Http404("Live frame is not available.")

        frame_path = (
            Path(settings.MEDIA_ROOT)
            / "hospital_operations"
            / "live"
            / f"analysis_{analysis.id}_latest.jpg"
        )

        if not frame_path.is_file():
            raise Http404("Live frame is not available yet.")

        response = FileResponse(
            frame_path.open("rb"),
            content_type="image/jpeg",
        )

        response["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response["Pragma"] = "no-cache"

        return response
