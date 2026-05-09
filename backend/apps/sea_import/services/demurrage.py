"""Demurrage / detention billable days and amounts (Decimal)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError

from apps.sea_import.models import SeaImportDemurrageDetention


def inclusive_calendar_days(start: date, end: date) -> int:
    if end < start:
        raise ValidationError("End date must be on or after start date.")
    return (end - start).days + 1


def calculate_demurrage_charge(
    *,
    period_start: date,
    period_end: date,
    free_days: int,
    daily_rate: Decimal,
) -> tuple[int, Decimal]:
    """Returns (billable_days, calculated_amount)."""
    total = inclusive_calendar_days(period_start, period_end)
    billable = max(0, total - int(free_days))
    amount = (Decimal(billable) * daily_rate).quantize(Decimal("0.01"))
    return billable, amount


def apply_calculation_to_record(row: SeaImportDemurrageDetention) -> SeaImportDemurrageDetention:
    billable, amount = calculate_demurrage_charge(
        period_start=row.period_start,
        period_end=row.period_end,
        free_days=row.free_days,
        daily_rate=row.daily_rate,
    )
    row.billable_days = billable
    row.calculated_amount = amount
    row.save(update_fields=["billable_days", "calculated_amount", "updated_at"])
    return row
