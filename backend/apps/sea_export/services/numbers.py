"""Atomic document numbers for Sea Export."""

from __future__ import annotations

from datetime import date

from django.db import transaction

from apps.sea_export.models import SeaExportSequence, SeaExportSequenceKind


def generate_sea_export_no(*, tenant, kind: str, prefix: str, ref_date: date | None = None) -> str:
    d = ref_date or date.today()
    year = d.year
    with transaction.atomic():
        try:
            row = SeaExportSequence.objects.select_for_update().get(tenant=tenant, kind=kind, year=year)
        except SeaExportSequence.DoesNotExist:
            SeaExportSequence.objects.create(tenant=tenant, kind=kind, year=year, last_sequence=0)
            row = SeaExportSequence.objects.select_for_update().get(tenant=tenant, kind=kind, year=year)
        row.last_sequence += 1
        row.save(update_fields=["last_sequence", "updated_at"])
        seq = row.last_sequence
    return f"{prefix}-{year}-{seq:05d}"


def generate_booking_no(*, tenant, ref_date: date | None = None) -> str:
    return generate_sea_export_no(
        tenant=tenant,
        kind=SeaExportSequenceKind.BOOKING,
        prefix="SX-BK",
        ref_date=ref_date,
    )


def generate_load_plan_transaction_no(*, tenant, ref_date: date | None = None) -> str:
    return generate_sea_export_no(
        tenant=tenant,
        kind=SeaExportSequenceKind.LOAD_PLAN,
        prefix="SX-LP",
        ref_date=ref_date,
    )
