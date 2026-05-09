"""Warehouse API under /api/v1/tenant/warehouse/."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.warehouse.views import (
    WarehouseAdjustmentViewSet,
    WarehouseDamageLossViewSet,
    WarehouseInwardViewSet,
    WarehouseItemViewSet,
    WarehouseLocationViewSet,
    WarehouseMovementReportView,
    WarehouseMovementViewSet,
    WarehouseOutwardViewSet,
    WarehouseQuickJobView,
    WarehouseStockBalanceViewSet,
    WarehouseStockReportView,
    WarehouseTransferViewSet,
)

router = SimpleRouter()
router.register(r"locations", WarehouseLocationViewSet, basename="warehouse-locations")
router.register(r"items", WarehouseItemViewSet, basename="warehouse-items")
router.register(r"inwards", WarehouseInwardViewSet, basename="warehouse-inwards")
router.register(r"outwards", WarehouseOutwardViewSet, basename="warehouse-outwards")
router.register(r"stock-balances", WarehouseStockBalanceViewSet, basename="warehouse-stock-balances")
router.register(r"movements", WarehouseMovementViewSet, basename="warehouse-movements")
router.register(r"transfers", WarehouseTransferViewSet, basename="warehouse-transfers")
router.register(r"damage-losses", WarehouseDamageLossViewSet, basename="warehouse-damage-losses")
router.register(r"adjustments", WarehouseAdjustmentViewSet, basename="warehouse-adjustments")

urlpatterns = [
    path("reports/stock/", WarehouseStockReportView.as_view(), name="warehouse-stock-report"),
    path("reports/movements/", WarehouseMovementReportView.as_view(), name="warehouse-movement-report"),
    path("quick-job/", WarehouseQuickJobView.as_view(), name="warehouse-quick-job"),
    path("", include(router.urls)),
]
