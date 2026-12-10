
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import MedicalImagingAnalysis
from .serializers import MedicalImagingAnalysisSerializer
from .chest_xray_engine import get_chest_xray_engine
from .brain_tumor_engine import get_brain_tumor_engine
from .bone_fracture_engine import get_bone_fracture_engine


class MedicalImagingAnalysisListCreateView(generics.ListCreateAPIView):
    queryset = MedicalImagingAnalysis.objects.all()
    serializer_class = MedicalImagingAnalysisSerializer


class ChestXrayPredictionView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]

    def post(self, request):
        image_file = request.FILES.get("image")

        if not image_file:
            return Response(
                {"error": "Please upload a chest X-ray image."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        analysis = MedicalImagingAnalysis.objects.create(
            feature=MedicalImagingAnalysis.Feature.CHEST_XRAY,
            image=image_file,
            status=MedicalImagingAnalysis.Status.PROCESSING,
        )

        try:
            engine = get_chest_xray_engine()
            result = engine.predict(analysis.image.path)

            analysis.result = result
            analysis.status = MedicalImagingAnalysis.Status.COMPLETED
            analysis.save(update_fields=["result", "status", "updated_at"])

            return Response({
                "message": "Chest X-ray analysis completed.",
                "analysis": MedicalImagingAnalysisSerializer(analysis).data,
            })

        except Exception:
            analysis.status = MedicalImagingAnalysis.Status.FAILED
            analysis.error_message = "Chest X-ray analysis failed."
            analysis.save(update_fields=["status", "error_message", "updated_at"])

            return Response(
                {"error": "Chest X-ray analysis failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class BrainTumorSegmentationView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]

    def post(self, request):

        image_file = request.FILES.get("image")

        if not image_file:
            return Response(
                {"error": "Please upload an MRI image."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = MedicalImagingAnalysisSerializer(
            data={
                "feature": MedicalImagingAnalysis.Feature.BRAIN_TUMOR,
                "image": image_file,
            }
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        analysis = serializer.save(
            status=MedicalImagingAnalysis.Status.PROCESSING
        )

        try:
            engine = get_brain_tumor_engine()
            result = engine.predict(analysis.image.path)

            # Save segmentation mask
            mask_buffer = BytesIO()
            result["segmentation_mask"].save(mask_buffer, format="PNG")

            mask_path = default_storage.save(
                f"medical_imaging/brain_tumor/results/{analysis.id}_mask.png",
                ContentFile(mask_buffer.getvalue()),
            )

            # Save probability map
            probability_buffer = BytesIO()
            result["probability_map"].save(
                probability_buffer,
                format="PNG",
            )

            probability_path = default_storage.save(
                f"medical_imaging/brain_tumor/results/{analysis.id}_probability.png",
                ContentFile(probability_buffer.getvalue()),
            )

            # Store JSON-compatible results
            analysis.result = {
                "prediction": result["prediction"],
                "tumor_detected": result["tumor_detected"],
                "tumor_area_pixels": result["tumor_area_pixels"],
                "segmentation_mask_url": default_storage.url(mask_path),
                "probability_map_url": default_storage.url(probability_path),
                "model": result["model"],
                "input_size": result["input_size"],
                "device": result["device"],
                "disclaimer": result["disclaimer"],
            }

            analysis.status = MedicalImagingAnalysis.Status.COMPLETED
            analysis.save(update_fields=["result", "status", "updated_at"])

            return Response(
                {
                    "message": "Brain Tumor segmentation completed.",
                    "analysis": MedicalImagingAnalysisSerializer(analysis).data,
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            analysis.status = MedicalImagingAnalysis.Status.FAILED
            analysis.error_message = "Brain Tumor segmentation failed."
            analysis.save(
                update_fields=["status", "error_message", "updated_at"]
            )

            return Response(
                {"error": "Brain Tumor segmentation failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class BoneFractureDetectionView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]

    def post(self, request):
        image_file = request.FILES.get("image")

        if not image_file:
            return Response(
                {"error": "Please upload an X-ray image."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = MedicalImagingAnalysisSerializer(
            data={
                "feature": MedicalImagingAnalysis.Feature.BONE_FRACTURE,
                "image": image_file,
            }
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        analysis = serializer.save(
            status=MedicalImagingAnalysis.Status.PROCESSING
        )

        try:
            engine = get_bone_fracture_engine()
            result = engine.predict(analysis.image.path)

            # Save annotated X-ray image
            image_buffer = BytesIO()
            result["annotated_image"].save(
                image_buffer,
                format="PNG",
            )

            annotated_path = default_storage.save(
                f"medical_imaging/bone_fracture/results/{analysis.id}_annotated.png",
                ContentFile(image_buffer.getvalue()),
            )

            analysis.result = {
                "fracture_detected": result["fracture_detected"],
                "total_detections": result["total_detections"],
                "detections": result["detections"],
                "annotated_image_url": default_storage.url(annotated_path),
                "model": result["model"],
                "confidence_threshold": result["confidence_threshold"],
                "disclaimer": result["disclaimer"],
            }

            analysis.status = MedicalImagingAnalysis.Status.COMPLETED
            analysis.save(update_fields=["result", "status", "updated_at"])

            return Response(
                {
                    "message": "Bone fracture detection completed.",
                    "analysis": MedicalImagingAnalysisSerializer(analysis).data,
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            analysis.status = MedicalImagingAnalysis.Status.FAILED
            analysis.error_message = "Bone fracture detection failed."
            analysis.save(
                update_fields=["status", "error_message", "updated_at"]
            )

            return Response(
                {"error": "Bone fracture detection failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
