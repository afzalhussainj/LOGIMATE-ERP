"""High-level tenant dashboard numbers."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import F, Q, Sum
from django.utils import timezone

from apps.accounts.models import Account, AccountType, LedgerEntry
from apps.foundation.models import Job, JobModuleType, JobStatus
from apps.opfinance.models import Expense, Invoice, OperationalDocStatus
from apps.opfinance.services.reporting import profitability_aggregate
from apps.trucking.models import TruckingTrip, TruckingTripStatus

from apps.reporting.services.operational import shipment_status_summary, warehouse_summary


def tenant_dashboard_summary(
    *,
    tenant_id: int,
    branch_id: int | None = None,
) -> dict[str, Any]:
    open_statuses = [
        JobStatus.DRAFT,
        JobStatus.OPEN,
        JobStatus.IN_PROGRESS,
    ]
    active_jobs = Job.objects.filter(tenant_id=tenant_id, status__in=open_statuses)
    if branch_id:
        active_jobs = active_jobs.filter(branch_id=branch_id)

    inv_qs = Invoice.objects.filter(tenant_id=tenant_id)
    exp_qs = Expense.objects.filter(tenant_id=tenant_id)
    if branch_id:
        inv_qs = inv_qs.filter(branch_id=branch_id)
        exp_qs = exp_qs.filter(branch_id=branch_id)

    pending_invoices = inv_qs.filter(status=OperationalDocStatus.DRAFT).count()
    pending_expenses = exp_qs.filter(status=OperationalDocStatus.DRAFT).count()

    ar_accounts = Account.objects.filter(
        tenant_id=tenant_id,
        account_type=AccountType.ASSET,
        linked_party_id__isnull=False,
    ).values_list("id", flat=True)
    outstanding_ar = Decimal("0")
    if ar_accounts:
        le = LedgerEntry.objects.filter(tenant_id=tenant_id, account_id__in=ar_accounts, party_id__isnull=False)
        if branch_id:
            le = le.filter(voucher__branch_id=branch_id)
        agg = le.aggregate(sdr=Sum("amount_base_debit"), scr=Sum("amount_base_credit"))
        dr = agg["sdr"] or Decimal("0")
        cr = agg["scr"] or Decimal("0")
        outstanding_ar = dr - cr

    ap_accounts = Account.objects.filter(
        tenant_id=tenant_id,
        account_type=AccountType.LIABILITY,
        linked_party_id__isnull=False,
    ).values_list("id", flat=True)
    outstanding_ap = Decimal("0")
    if ap_accounts:
        le = LedgerEntry.objects.filter(tenant_id=tenant_id, account_id__in=ap_accounts, party_id__isnull=False)
        if branch_id:
            le = le.filter(voucher__branch_id=branch_id)
        agg = le.aggregate(sdr=Sum("amount_base_debit"), scr=Sum("amount_base_credit"))
        dr = agg["sdr"] or Decimal("0")
        cr = agg["scr"] or Decimal("0")
        outstanding_ap = cr - dr

    profit_snapshot = profitability_aggregate(tenant_id=tenant_id)

    profit_by_module: dict[str, dict[str, str]] = {}
    for choice in JobModuleType:
        agg = profitability_aggregate(tenant_id=tenant_id, module_type=choice.value)
        profit_by_module[choice.value] = {
            "total_revenue": agg["total_revenue"],
            "total_expense": agg["total_expense"],
            "gross_profit": agg["gross_profit"],
        }

    shipments = shipment_status_summary(tenant_id=tenant_id, module=None)
    wh = warehouse_summary(tenant_id=tenant_id)

    now = timezone.now()
    delay_qs = TruckingTrip.objects.filter(tenant_id=tenant_id).filter(
        Q(planned_delivery_at__lt=now)
        & ~Q(status__in=[TruckingTripStatus.COMPLETED, TruckingTripStatus.DELIVERED])
    )
    late_vs_plan = TruckingTrip.objects.filter(
        tenant_id=tenant_id,
        actual_delivery_at__isnull=False,
        planned_delivery_at__isnull=False,
    ).filter(actual_delivery_at__gt=F("planned_delivery_at"))

    return {
        "active_jobs": active_jobs.count(),
        "pending_invoices": pending_invoices,
        "pending_expenses": pending_expenses,
        "outstanding_receivables": str(outstanding_ar.quantize(Decimal("0.01"))),
        "outstanding_payables": str(outstanding_ap.quantize(Decimal("0.01"))),
        "profitability_all_jobs": {
            "total_revenue": profit_snapshot["total_revenue"],
            "total_expense": profit_snapshot["total_expense"],
            "gross_profit": profit_snapshot["gross_profit"],
            "base_currency_code": profit_snapshot.get("base_currency_code"),
        },
        "profit_by_module": profit_by_module,
        "shipments": shipments,
        "warehouse": wh,
        "trucking": {
            "open_late_vs_now": delay_qs.count(),
            "delivered_later_than_planned": late_vs_plan.count(),
        },
    }
