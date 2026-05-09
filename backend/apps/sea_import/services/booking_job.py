"""Create foundation Job when a Sea Import booking is created."""

from __future__ import annotations

from apps.foundation.models import Job, JobModuleType, JobStatus, TradeDirection
from apps.foundation.services.job_number import generate_job_no


def create_sea_import_job_for_booking(*, tenant, branch, customer) -> Job:
    return Job.objects.create(
        tenant=tenant,
        branch=branch,
        job_no=generate_job_no(
            tenant=tenant,
            module_type=JobModuleType.SEA_IMPORT,
            branch=branch,
        ),
        module_type=JobModuleType.SEA_IMPORT,
        direction=TradeDirection.IMPORT,
        primary_customer=customer,
        shipper=None,
        consignee=None,
        origin="",
        destination="",
        status=JobStatus.DRAFT,
    )
