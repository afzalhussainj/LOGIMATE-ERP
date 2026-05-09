"""Sea Import API at /api/v1/tenant/sea-import/."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.sea_import.views import (
    SeaImportBookingViewSet,
    SeaImportContainerViewSet,
    SeaImportDeliveryOrderViewSet,
    SeaImportDemurrageDetentionViewSet,
    SeaImportHBLViewSet,
    SeaImportMBLViewSet,
    SeaImportPortViewSet,
    SeaImportReportsSummaryView,
    SeaImportVesselViewSet,
)

router = DefaultRouter()
router.register(r"bookings", SeaImportBookingViewSet, basename="sea-import-bookings")
router.register(r"mbls", SeaImportMBLViewSet, basename="sea-import-mbls")
router.register(r"hbls", SeaImportHBLViewSet, basename="sea-import-hbls")
router.register(r"containers", SeaImportContainerViewSet, basename="sea-import-containers")
router.register(r"demurrage", SeaImportDemurrageDetentionViewSet, basename="sea-import-demurrage")
router.register(r"delivery-orders", SeaImportDeliveryOrderViewSet, basename="sea-import-delivery-orders")
router.register(r"ports", SeaImportPortViewSet, basename="sea-import-ports")
router.register(r"vessels", SeaImportVesselViewSet, basename="sea-import-vessels")

urlpatterns = [
    path("reports/summary/", SeaImportReportsSummaryView.as_view(), name="sea-import-reports-summary"),
    path("", include(router.urls)),
]
