"""Atomic job number generation per tenant, module, and calendar year."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from django.db import transaction

from apps.foundation.models import JobModuleType, JobNumberSequence

if TYPE_CHECKING:
    from apps.foundation.models import Branch
    from apps.tenants.models import Tenant

_MODULE_PREFIX: dict[str, str] = {
    JobModuleType.AIR_IMPORT: "AI",
    JobModuleType.AIR_EXPORT: "AE",
    JobModuleType.SEA_IMPORT: "SI",
    JobModuleType.SEA_EXPORT: "SE",
    JobModuleType.CUSTOM_CLEARANCE: "CC",
    JobModuleType.WAREHOUSE: "WH",
    JobModuleType.TRUCKING: "TK",
}


def generate_job_no(
    *,
    tenant: Tenant,
    module_type: str,
    branch: Branch | None = None,
    ref_date: date | None = None,
) -> str:
    """
    Generate a unique job number for the tenant.

    Format: [{branch_code}-]{MODULE}-{YYYY}-{seq:05d}
    Sequence is unique per (tenant, module_type, calendar year).
    """
    d = ref_date or date.today()
    year = d.year
    prefix = _MODULE_PREFIX.get(module_type, "JB")

    with transaction.atomic():
        try:
            seq_row = JobNumberSequence.objects.select_for_update().get(
                tenant=tenant,
                module_type=module_type,
                year=year,
            )
        except JobNumberSequence.DoesNotExist:
            JobNumberSequence.objects.create(
                tenant=tenant,
                module_type=module_type,
                year=year,
                last_sequence=0,
            )
            seq_row = JobNumberSequence.objects.select_for_update().get(
                tenant=tenant,
                module_type=module_type,
                year=year,
            )
        seq_row.last_sequence += 1
        seq_row.save(update_fields=["last_sequence", "updated_at"])
        seq = seq_row.last_sequence

    branch_part = f"{branch.code}-" if branch else ""
    return f"{branch_part}{prefix}-{year}-{seq:05d}"
