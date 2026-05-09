"""Trucking API under /api/v1/tenant/trucking/."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.trucking.views import (
    TruckingContainerViewSet,
    TruckingDeliveryConfirmationViewSet,
    TruckingDriverViewSet,
    TruckingQuickJobView,
    TruckingReportView,
    TruckingTripViewSet,
    TruckingVehicleViewSet,
)

router = SimpleRouter()
router.register(r"vehicles", TruckingVehicleViewSet, basename="trucking-vehicles")
router.register(r"drivers", TruckingDriverViewSet, basename="trucking-drivers")
router.register(r"containers", TruckingContainerViewSet, basename="trucking-containers")
router.register(r"trips", TruckingTripViewSet, basename="trucking-trips")
router.register(r"delivery-confirmations", TruckingDeliveryConfirmationViewSet, basename="trucking-delivery-confirmations")

urlpatterns = [
    path("reports/summary/", TruckingReportView.as_view(), name="trucking-report-summary"),
    path("quick-job/", TruckingQuickJobView.as_view(), name="trucking-quick-job"),
    path("", include(router.urls)),
]
