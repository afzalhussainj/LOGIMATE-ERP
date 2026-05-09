"""Operational finance API mounted under /api/v1/tenant/opfinance/."""

from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.opfinance.views import (
    CreditNoteViewSet,
    DebitNoteViewSet,
    ExpenseViewSet,
    InvoiceViewSet,
    ProfitabilityReportView,
)

router = SimpleRouter()
router.register(r"expenses", ExpenseViewSet, basename="opfinance-expenses")
router.register(r"invoices", InvoiceViewSet, basename="opfinance-invoices")
router.register(r"debit-notes", DebitNoteViewSet, basename="opfinance-debit-notes")
router.register(r"credit-notes", CreditNoteViewSet, basename="opfinance-credit-notes")

urlpatterns = [
    path("profitability/", ProfitabilityReportView.as_view(), name="opfinance-profitability"),
    path("", include(router.urls)),
]
