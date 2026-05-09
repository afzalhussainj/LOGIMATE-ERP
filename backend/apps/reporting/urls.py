"""URLs mounted at /api/v1/tenant/reporting/."""

from django.urls import path

from apps.reporting.views import (
    AgingReportView,
    BalanceSheetReportView,
    BudgetVarianceReportView,
    CashFlowReportView,
    ContainerOperationalView,
    DashboardSummaryView,
    ExchangeGainLossReportView,
    InvoiceHistoryOperationalView,
    JobStatusOperationalView,
    OutstandingReportView,
    ProfitLossReportView,
    ShipmentStatusOperationalView,
    TruckingOperationalView,
    UnifiedAuditTrailView,
    UnbalancedVouchersView,
    WarehouseOperationalView,
)

urlpatterns = [
    path("dashboard/summary/", DashboardSummaryView.as_view(), name="reporting-dashboard-summary"),
    path("financial/balance-sheet/", BalanceSheetReportView.as_view(), name="reporting-bs"),
    path("financial/profit-loss/", ProfitLossReportView.as_view(), name="reporting-pl"),
    path("financial/cash-flow/", CashFlowReportView.as_view(), name="reporting-cf"),
    path("financial/outstanding/", OutstandingReportView.as_view(), name="reporting-outstanding"),
    path("financial/aging/", AgingReportView.as_view(), name="reporting-aging"),
    path("financial/exchange-gain-loss/", ExchangeGainLossReportView.as_view(), name="reporting-fx"),
    path("financial/budget-variance/", BudgetVarianceReportView.as_view(), name="reporting-budget"),
    path("operational/job-status/", JobStatusOperationalView.as_view(), name="reporting-job-status"),
    path("operational/invoice-history/", InvoiceHistoryOperationalView.as_view(), name="reporting-inv-hist"),
    path("operational/shipments/", ShipmentStatusOperationalView.as_view(), name="reporting-shipments"),
    path("operational/containers/", ContainerOperationalView.as_view(), name="reporting-containers"),
    path("operational/trucking/", TruckingOperationalView.as_view(), name="reporting-trucking"),
    path("operational/warehouse/", WarehouseOperationalView.as_view(), name="reporting-wh"),
    path("audit/unified/", UnifiedAuditTrailView.as_view(), name="reporting-audit-unified"),
    path("audit/unbalanced-vouchers/", UnbalancedVouchersView.as_view(), name="reporting-unbalanced"),
]
