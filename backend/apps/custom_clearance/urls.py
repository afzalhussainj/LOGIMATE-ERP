"""Custom clearance API at /api/v1/tenant/custom-clearance/."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.custom_clearance.views import (
    ClearanceCostingLineViewSet,
    ClearanceJobSheetViewSet,
    ClearancePaymentChallanViewSet,
    CustomClearanceReportsSummaryView,
    GoodsDeclarationItemViewSet,
    GoodsDeclarationViewSet,
)

router = DefaultRouter()
router.register(r"job-sheets", ClearanceJobSheetViewSet, basename="cc-job-sheets")
router.register(r"goods-declarations", GoodsDeclarationViewSet, basename="cc-goods-declarations")
router.register(r"goods-declaration-items", GoodsDeclarationItemViewSet, basename="cc-gd-items")
router.register(r"challans", ClearancePaymentChallanViewSet, basename="cc-challans")
router.register(r"costing-lines", ClearanceCostingLineViewSet, basename="cc-costing-lines")

urlpatterns = [
    path("reports/summary/", CustomClearanceReportsSummaryView.as_view(), name="cc-reports-summary"),
    path("", include(router.urls)),
]
