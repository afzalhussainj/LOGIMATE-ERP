"""Create foundation jobs for trucking module."""

from __future__ import annotations

from apps.foundation.models import Job, JobModuleType, JobStatus, TradeDirection
from apps.foundation.services.job_number import generate_job_no


def create_trucking_job(*, tenant, branch, primary_customer, salesperson=None, shipper=None, consignee=None) -> Job:
    return Job.objects.create(
        tenant=tenant,
        branch=branch,
        job_no=generate_job_no(
            tenant=tenant,
            module_type=JobModuleType.TRUCKING,
            branch=branch,
        ),
        module_type=JobModuleType.TRUCKING,
        direction=TradeDirection.IMPORT,
        primary_customer=primary_customer,
        shipper=shipper,
        consignee=consignee,
        salesperson=salesperson,
        origin="",
        destination="",
        status=JobStatus.OPEN,
    )
