
from rest_framework.routers import DefaultRouter

from .views import (
    AmbulanceViewSet,
    BloodInventoryViewSet,
    CasualtyQueueViewSet,
    WheelchairViewSet,
)


app_name = "casualty"

router = DefaultRouter()

router.register("queue", CasualtyQueueViewSet, basename="queue")
router.register("wheelchairs", WheelchairViewSet, basename="wheelchairs")
router.register("blood-inventory", BloodInventoryViewSet, basename="blood-inventory")
router.register("ambulances", AmbulanceViewSet, basename="ambulances")

urlpatterns = router.urls
