"""Warehouse document numbering."""

from __future__ import annotations

from django.db import transaction

from apps.tenants.models import Tenant
from apps.warehouse.models import WarehouseSequence, WarehouseSequenceKind


def generate_wh_document_no(*, tenant: Tenant, kind: str, ref_year: int) -> str:
    prefix = "WIN" if kind == WarehouseSequenceKind.INWARD else "WOUT"
    with transaction.atomic():
        row, _ = WarehouseSequence.objects.select_for_update().get_or_create(
            tenant=tenant,
            kind=kind,
            year=ref_year,
            defaults={"last_sequence": 0},
        )
        row.last_sequence += 1
        row.save(update_fields=["last_sequence"])
        seq = row.last_sequence
    return f"{prefix}-{ref_year}-{seq:05d}"
