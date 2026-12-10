
from django.contrib import admin

from .models import HospitalOperationsAnalysis


@admin.register(HospitalOperationsAnalysis)
class HospitalOperationsAnalysisAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "feature",
        "status",
        "created_at",
    )

    list_filter = (
        "feature",
        "status",
        "created_at",
    )

    search_fields = (
        "error_message",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)
