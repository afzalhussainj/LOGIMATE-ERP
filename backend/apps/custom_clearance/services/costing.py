"""Aggregate costing grid totals on job sheet."""

from __future__ import annotations

from decimal import Decimal

from django.db.models import Sum

from apps.custom_clearance.models import ClearanceCostingLineKind, ClearanceJobSheet


def sheet_costing_summary(*, job_sheet: ClearanceJobSheet) -> dict[str, str]:
    qs = job_sheet.costing_lines.all()
    costs = qs.filter(kind=ClearanceCostingLineKind.COST).aggregate(t=Sum("amount"))["t"] or Decimal("0")
    rev = qs.filter(kind=ClearanceCostingLineKind.REVENUE).aggregate(t=Sum("amount"))["t"] or Decimal("0")
    margin = rev - costs
    return {
        "total_cost": str(costs.quantize(Decimal("0.01"))),
        "total_revenue": str(rev.quantize(Decimal("0.01"))),
        "margin": str(margin.quantize(Decimal("0.01"))),
    }
