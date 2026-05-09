"""Accounting API routes (mounted under /api/v1/tenant/accounts/)."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.accounts.config_views import TenantAccountingConfigView
from apps.accounts.views import (
    AccountingAuditLogViewSet,
    AccountViewSet,
    ChequeViewSet,
    LedgerReportView,
    TrialBalanceView,
    VoucherViewSet,
)

router = SimpleRouter()
router.register(r"chart", AccountViewSet, basename="accounts-chart")
router.register(r"vouchers", VoucherViewSet, basename="accounts-vouchers")
router.register(r"cheques", ChequeViewSet, basename="accounts-cheques")
router.register(r"audit-log", AccountingAuditLogViewSet, basename="accounts-audit-log")

urlpatterns = [
    path("configuration/", TenantAccountingConfigView.as_view(), name="accounts-configuration"),
    path("reports/ledger/", LedgerReportView.as_view(), name="accounts-ledger-report"),
    path("reports/trial-balance/", TrialBalanceView.as_view(), name="accounts-trial-balance"),
    path("", include(router.urls)),
]
