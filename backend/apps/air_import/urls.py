"""Air Import API at /api/v1/tenant/air-import/."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.air_import.views import (
    AirImportAmendmentViewSet,
    AirImportDeliveryOrderViewSet,
    AirImportHAWBViewSet,
    AirImportMAWBViewSet,
)

router = DefaultRouter()
router.register(r"mawbs", AirImportMAWBViewSet, basename="air-import-mawbs")
router.register(r"hawbs", AirImportHAWBViewSet, basename="air-import-hawbs")
router.register(r"delivery-orders", AirImportDeliveryOrderViewSet, basename="air-import-delivery-orders")
router.register(r"amendments", AirImportAmendmentViewSet, basename="air-import-amendments")

urlpatterns = [
    path("", include(router.urls)),
]
