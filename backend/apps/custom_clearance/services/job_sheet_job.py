"""Foundation Job + clearance module linkage."""

from __future__ import annotations

from apps.foundation.models import Job, JobModuleType, JobStatus, TradeDirection
from apps.foundation.services.job_number import generate_job_no


def create_clearance_job(
    *,
    tenant,
    branch,
    primary_customer,
    shipper=None,
    consignee=None,
    salesperson=None,
) -> Job:
    return Job.objects.create(
        tenant=tenant,
        branch=branch,
        job_no=generate_job_no(
            tenant=tenant,
            module_type=JobModuleType.CUSTOM_CLEARANCE,
            branch=branch,
        ),
        module_type=JobModuleType.CUSTOM_CLEARANCE,
        direction=TradeDirection.IMPORT,
        primary_customer=primary_customer,
        shipper=shipper,
        consignee=consignee,
        salesperson=salesperson,
        origin="",
        destination="",
        status=JobStatus.OPEN,
    )
