"""Trip document numbering."""

from __future__ import annotations

from django.db import transaction

from apps.tenants.models import Tenant
from apps.trucking.models import TruckingSequence, TruckingSequenceKind


def generate_trip_no(*, tenant: Tenant, ref_year: int) -> str:
    prefix = "TRP"
    with transaction.atomic():
        seq, _ = TruckingSequence.objects.select_for_update().get_or_create(
            tenant=tenant,
            kind=TruckingSequenceKind.TRIP,
            year=ref_year,
            defaults={"last_sequence": 0},
        )
        seq.last_sequence += 1
        seq.save(update_fields=["last_sequence", "updated_at"])
        n = seq.last_sequence
    return f"{prefix}-{ref_year}-{n:05d}"
