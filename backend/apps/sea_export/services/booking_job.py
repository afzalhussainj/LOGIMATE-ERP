"""Create foundation Job for Sea Export bookings."""

from __future__ import annotations

from apps.foundation.models import Job, JobModuleType, JobStatus, TradeDirection
from apps.foundation.services.job_number import generate_job_no


def create_sea_export_job_for_booking(*, tenant, branch, customer, shipper) -> Job:
    return Job.objects.create(
        tenant=tenant,
        branch=branch,
        job_no=generate_job_no(
            tenant=tenant,
            module_type=JobModuleType.SEA_EXPORT,
            branch=branch,
        ),
        module_type=JobModuleType.SEA_EXPORT,
        direction=TradeDirection.EXPORT,
        primary_customer=customer,
        shipper=shipper,
        consignee=None,
        origin="",
        destination="",
        status=JobStatus.DRAFT,
    )


def create_sea_export_job_for_hbl(*, tenant, branch, customer, shipper, consignee, origin: str, destination: str) -> Job:
    return Job.objects.create(
        tenant=tenant,
        branch=branch,
        job_no=generate_job_no(
            tenant=tenant,
            module_type=JobModuleType.SEA_EXPORT,
            branch=branch,
        ),
        module_type=JobModuleType.SEA_EXPORT,
        direction=TradeDirection.EXPORT,
        primary_customer=customer,
        shipper=shipper,
        consignee=consignee,
        origin=origin or "",
        destination=destination or "",
        status=JobStatus.OPEN,
    )
