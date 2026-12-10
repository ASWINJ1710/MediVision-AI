
from django.contrib import admin

from .models import (
    Ambulance,
    BloodInventory,
    CasualtyQueue,
    Wheelchair,
)


@admin.register(CasualtyQueue)
class CasualtyQueueAdmin(admin.ModelAdmin):
    list_display = (
        "token_number",
        "priority",
        "status",
        "created_at",
    )
    list_filter = ("priority", "status")
    search_fields = ("token_number", "patient_reference")
    ordering = ("created_at",)


@admin.register(Wheelchair)
class WheelchairAdmin(admin.ModelAdmin):
    list_display = (
        "wheelchair_id",
        "location",
        "status",
        "updated_at",
    )
    list_filter = ("status",)
    search_fields = ("wheelchair_id", "location")


@admin.register(BloodInventory)
class BloodInventoryAdmin(admin.ModelAdmin):
    list_display = (
        "blood_group",
        "units_available",
        "updated_at",
    )
    list_filter = ("blood_group",)


@admin.register(Ambulance)
class AmbulanceAdmin(admin.ModelAdmin):
    list_display = (
        "vehicle_number",
        "location",
        "status",
        "updated_at",
    )
    list_filter = ("status",)
    search_fields = ("vehicle_number", "location")
