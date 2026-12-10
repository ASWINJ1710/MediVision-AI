
from django.db import models


class CasualtyQueue(models.Model):

    class Priority(models.TextChoices):
        NORMAL = "normal", "Normal"
        URGENT = "urgent", "Urgent"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    token_number = models.CharField(max_length=30, unique=True)
    patient_reference = models.CharField(max_length=50, blank=True)
    priority = models.CharField(
        max_length=15,
        choices=Priority.choices,
        default=Priority.NORMAL,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.WAITING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-priority", "created_at"]

    def __str__(self):
        return f"{self.token_number} - {self.status}"


class Wheelchair(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        IN_USE = "in_use", "In Use"
        MAINTENANCE = "maintenance", "Under Maintenance"

    wheelchair_id = models.CharField(max_length=30, unique=True)
    location = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["wheelchair_id"]

    def __str__(self):
        return f"{self.wheelchair_id} - {self.status}"


class BloodInventory(models.Model):

    class BloodGroup(models.TextChoices):
        A_POSITIVE = "A+", "A+"
        A_NEGATIVE = "A-", "A-"
        B_POSITIVE = "B+", "B+"
        B_NEGATIVE = "B-", "B-"
        AB_POSITIVE = "AB+", "AB+"
        AB_NEGATIVE = "AB-", "AB-"
        O_POSITIVE = "O+", "O+"
        O_NEGATIVE = "O-", "O-"

    blood_group = models.CharField(
        max_length=3,
        choices=BloodGroup.choices,
        unique=True,
    )
    units_available = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["blood_group"]
        verbose_name = "Blood Inventory"
        verbose_name_plural = "Blood Inventory"

    def __str__(self):
        return f"{self.blood_group} - {self.units_available} units"


class Ambulance(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        DISPATCHED = "dispatched", "Dispatched"
        MAINTENANCE = "maintenance", "Under Maintenance"

    vehicle_number = models.CharField(max_length=30, unique=True)
    location = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["vehicle_number"]

    def __str__(self):
        return f"{self.vehicle_number} - {self.status}"
