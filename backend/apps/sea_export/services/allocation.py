"""Validate load-plan allocations against HBL declared cargo."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Sum

from apps.sea_export.models import SeaExportHBL, SeaExportLoadPlanLine


def total_allocated_cbm_for_hbl(*, hbl_id: int, exclude_line_id: int | None = None) -> Decimal:
    qs = SeaExportLoadPlanLine.objects.filter(hbl_id=hbl_id)
    if exclude_line_id:
        qs = qs.exclude(pk=exclude_line_id)
    t = qs.aggregate(s=Sum("allocated_cbm"))["s"]
    return t or Decimal("0.0000")


def assert_allocation_within_hbl_cbm(*, hbl: SeaExportHBL, allocated_cbm: Decimal, exclude_line_id: int | None = None) -> None:
    used = total_allocated_cbm_for_hbl(hbl_id=hbl.pk, exclude_line_id=exclude_line_id)
    limit = hbl.cbm
    if used + allocated_cbm > limit + Decimal("0.0001"):
        raise ValidationError(
            {"allocated_cbm": f"Allocation exceeds HBL CBM ({limit}); already allocated {used}."}
        )
