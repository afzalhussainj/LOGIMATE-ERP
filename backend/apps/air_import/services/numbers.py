"""Atomic document numbers for Air Import (DO, Amendment)."""

from __future__ import annotations

from datetime import date

from django.db import transaction

from apps.air_import.models import AirImportSequence


def generate_document_no(
    *,
    tenant,
    kind: str,
    ref_date: date | None = None,
    prefix: str,
) -> str:
    d = ref_date or date.today()
    year = d.year

    with transaction.atomic():
        try:
            row = AirImportSequence.objects.select_for_update().get(
                tenant=tenant,
                kind=kind,
                year=year,
            )
        except AirImportSequence.DoesNotExist:
            AirImportSequence.objects.create(
                tenant=tenant,
                kind=kind,
                year=year,
                last_sequence=0,
            )
            row = AirImportSequence.objects.select_for_update().get(
                tenant=tenant,
                kind=kind,
                year=year,
            )
        row.last_sequence += 1
        row.save(update_fields=["last_sequence", "updated_at"])
        seq = row.last_sequence

    return f"{prefix}-{year}-{seq:05d}"
