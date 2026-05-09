"""Commission preview from job profitability."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from apps.air_export.models import AirExportCommissionRule, CommissionBasis
from apps.foundation.models import Job
from apps.opfinance.services.reporting import profitability_aggregate


def pick_rule(*, tenant_id: int, rule_id: int | None) -> AirExportCommissionRule | None:
    qs = AirExportCommissionRule.objects.filter(tenant_id=tenant_id, is_active=True)
    if rule_id:
        return qs.filter(pk=rule_id).first()
    return qs.order_by("id").first()


def calculate_commission_amount(*, rule: AirExportCommissionRule, revenue: Decimal, profit: Decimal) -> Decimal:
    basis = rule.basis
    pct = rule.percent_rate or Decimal("0")
    fx = rule.fixed_amount or Decimal("0")
    if basis == CommissionBasis.REVENUE_PERCENT:
        return (revenue * pct / Decimal("100")).quantize(Decimal("0.01"))
    if basis == CommissionBasis.PROFIT_PERCENT:
        return (profit * pct / Decimal("100")).quantize(Decimal("0.01"))
    if basis == CommissionBasis.FIXED_PERCENT:
        return (revenue * pct / Decimal("100")).quantize(Decimal("0.01"))
    if basis == CommissionBasis.FIXED_AMOUNT:
        return fx.quantize(Decimal("0.01"))
    return Decimal("0.00")


def preview_job_commission(
    *,
    job: Job,
    rule_id: int | None = None,
    air_export_hawb_id: int | None = None,
) -> dict[str, Any]:
    """Uses posted-document profitability (same basis as reporting)."""

    prof = profitability_aggregate(
        tenant_id=job.tenant_id,
        job_id=job.pk,
        air_export_hawb_id=air_export_hawb_id,
    )
    revenue = Decimal(str(prof.get("total_revenue") or "0"))
    profit = Decimal(str(prof.get("gross_profit") or "0"))

    rule = pick_rule(tenant_id=job.tenant_id, rule_id=rule_id)
    if not rule:
        return {
            "job_id": job.pk,
            "salesperson_id": job.salesperson_id,
            "rule": None,
            "revenue_base": str(revenue),
            "profit_base": str(profit),
            "commission_amount": "0.00",
            "detail": "No active commission rule.",
        }

    amt = calculate_commission_amount(rule=rule, revenue=revenue, profit=profit)
    return {
        "job_id": job.pk,
        "salesperson_id": job.salesperson_id,
        "rule": {"id": rule.id, "name": rule.name, "basis": rule.basis},
        "revenue_base": str(revenue.quantize(Decimal("0.01"))),
        "profit_base": str(profit.quantize(Decimal("0.01"))),
        "commission_amount": str(amt),
        "detail": prof.get("detail"),
    }
