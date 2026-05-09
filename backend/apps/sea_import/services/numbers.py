"""Atomic document numbers for Sea Import (booking, delivery order)."""

from __future__ import annotations

from datetime import date

from django.db import transaction

from apps.sea_import.models import SeaImportSequence, SeaImportSequenceKind


def generate_sea_import_document_no(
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
            row = SeaImportSequence.objects.select_for_update().get(
                tenant=tenant,
                kind=kind,
                year=year,
            )
        except SeaImportSequence.DoesNotExist:
            SeaImportSequence.objects.create(
                tenant=tenant,
                kind=kind,
                year=year,
                last_sequence=0,
            )
            row = SeaImportSequence.objects.select_for_update().get(
                tenant=tenant,
                kind=kind,
                year=year,
            )
        row.last_sequence += 1
        row.save(update_fields=["last_sequence", "updated_at"])
        seq = row.last_sequence

    return f"{prefix}-{year}-{seq:05d}"


def generate_booking_no(*, tenant, ref_date: date | None = None) -> str:
    return generate_sea_import_document_no(
        tenant=tenant,
        kind=SeaImportSequenceKind.BOOKING,
        ref_date=ref_date,
        prefix="BK",
    )


def generate_delivery_order_no(*, tenant, ref_date: date | None = None) -> str:
    return generate_sea_import_document_no(
        tenant=tenant,
        kind=SeaImportSequenceKind.DELIVERY_ORDER,
        ref_date=ref_date,
        prefix="DO",
    )
