
from rest_framework import serializers

from .models import (
    Ambulance,
    BloodInventory,
    CasualtyQueue,
    Wheelchair,
)


class CasualtyQueueSerializer(serializers.ModelSerializer):

    class Meta:
        model = CasualtyQueue
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_token_number(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Token number cannot be empty."
            )

        return value

    def validate_patient_reference(self, value):
        return value.strip()


class WheelchairSerializer(serializers.ModelSerializer):

    class Meta:
        model = Wheelchair
        fields = "__all__"
        read_only_fields = ["id", "updated_at"]

    def validate_wheelchair_id(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Wheelchair ID cannot be empty."
            )

        return value

    def validate_location(self, value):
        return value.strip()


class BloodInventorySerializer(serializers.ModelSerializer):

    class Meta:
        model = BloodInventory
        fields = "__all__"
        read_only_fields = ["id", "updated_at"]

    def validate_units_available(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Available blood units cannot be negative."
            )

        return value


class AmbulanceSerializer(serializers.ModelSerializer):

    class Meta:
        model = Ambulance
        fields = "__all__"
        read_only_fields = ["id", "updated_at"]

    def validate_vehicle_number(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Ambulance vehicle number cannot be empty."
            )

        return value

    def validate_location(self, value):
        return value.strip()
