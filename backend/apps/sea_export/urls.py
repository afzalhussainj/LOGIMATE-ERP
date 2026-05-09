"""Sea Export API at /api/v1/tenant/sea-export/."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.sea_export.views import (
    SeaExportBookingViewSet,
    SeaExportContainerViewSet,
    SeaExportHBLViewSet,
    SeaExportLoadPlanLineViewSet,
    SeaExportLoadPlanViewSet,
    SeaExportMBLViewSet,
    SeaExportPortViewSet,
    SeaExportReportsSummaryView,
    SeaExportVesselViewSet,
)

router = DefaultRouter()
router.register(r"bookings", SeaExportBookingViewSet, basename="sea-export-bookings")
router.register(r"mbls", SeaExportMBLViewSet, basename="sea-export-mbls")
router.register(r"hbls", SeaExportHBLViewSet, basename="sea-export-hbls")
router.register(r"containers", SeaExportContainerViewSet, basename="sea-export-containers")
router.register(r"load-plans", SeaExportLoadPlanViewSet, basename="sea-export-load-plans")
router.register(r"load-plan-lines", SeaExportLoadPlanLineViewSet, basename="sea-export-load-plan-lines")
router.register(r"ports", SeaExportPortViewSet, basename="sea-export-ports")
router.register(r"vessels", SeaExportVesselViewSet, basename="sea-export-vessels")

urlpatterns = [
    path("reports/summary/", SeaExportReportsSummaryView.as_view(), name="sea-export-reports-summary"),
    path("", include(router.urls)),
]
