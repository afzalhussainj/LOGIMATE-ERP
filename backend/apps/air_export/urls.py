"""Air Export API at /api/v1/tenant/air-export/."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.air_export.views import (
    AirExportCommissionPreviewView,
    AirExportCommissionRuleViewSet,
    AirExportDocumentLogViewSet,
    AirExportHAWBViewSet,
    AirExportMAWBViewSet,
)

router = DefaultRouter()
router.register(r"mawbs", AirExportMAWBViewSet, basename="air-export-mawbs")
router.register(r"hawbs", AirExportHAWBViewSet, basename="air-export-hawbs")
router.register(r"commission-rules", AirExportCommissionRuleViewSet, basename="air-export-commission-rules")
router.register(r"document-logs", AirExportDocumentLogViewSet, basename="air-export-document-logs")

urlpatterns = [
    path("commission-preview/", AirExportCommissionPreviewView.as_view(), name="air-export-commission-preview"),
    path("", include(router.urls)),
]
