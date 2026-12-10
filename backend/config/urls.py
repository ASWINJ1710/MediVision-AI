
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    return Response({
        "platform": "MediVision AI",
        "message": "Intelligent Vision. Safer Healthcare.",
        "version": "1.0.0",
        "status": "online",
        "divisions": [
            "Patient Safety Intelligence",
            "Medical Imaging Intelligence",
            "Hospital Operations Intelligence",
            "Casualty Intelligence",
        ],
    })


urlpatterns = [
    path("admin/", admin.site.urls),

    # Public platform information
    path("api/v1/", api_root, name="api-root"),

    # Authentication
    path(
        "api/v1/auth/token/",
        obtain_auth_token,
        name="api-token",
    ),

    # Patient Safety Intelligence
    path(
        "api/v1/patient-safety/",
        include("apps.patient_safety.urls"),
    ),

    # Medical Imaging Intelligence
    path(
        "api/v1/medical-imaging/",
        include("apps.medical_imaging.urls"),
    ),

    # Hospital Operations Intelligence
    path(
        "api/v1/hospital-operations/",
        include("apps.hospital_operations.urls"),
    ),

    # Casualty Intelligence
    path(
        "api/v1/casualty/",
        include("apps.casualty.urls"),
    ),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
