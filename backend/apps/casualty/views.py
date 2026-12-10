
from rest_framework import viewsets

from .models import (
    Ambulance,
    BloodInventory,
    CasualtyQueue,
    Wheelchair,
)

from .serializers import (
    AmbulanceSerializer,
    BloodInventorySerializer,
    CasualtyQueueSerializer,
    WheelchairSerializer,
)


class CasualtyQueueViewSet(viewsets.ModelViewSet):
    queryset = CasualtyQueue.objects.all()
    serializer_class = CasualtyQueueSerializer


class WheelchairViewSet(viewsets.ModelViewSet):
    queryset = Wheelchair.objects.all()
    serializer_class = WheelchairSerializer


class BloodInventoryViewSet(viewsets.ModelViewSet):
    queryset = BloodInventory.objects.all()
    serializer_class = BloodInventorySerializer


class AmbulanceViewSet(viewsets.ModelViewSet):
    queryset = Ambulance.objects.all()
    serializer_class = AmbulanceSerializer
