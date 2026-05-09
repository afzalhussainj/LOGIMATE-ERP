"""Auto-create foundation Jobs for Air Import HAWBs."""

from __future__ import annotations

from apps.air_import.models import AirImportHAWBStatus
from apps.foundation.models import Job, JobModuleType, JobStatus, TradeDirection
from apps.foundation.services.job_number import generate_job_no


def create_air_import_job_for_hawb(*, tenant, branch, consignee, shipper, origin: str, destination: str) -> Job:
    """Primary customer = consignee (billing counterparty on import)."""
    job = Job.objects.create(
        tenant=tenant,
        branch=branch,
        job_no=generate_job_no(
            tenant=tenant,
            module_type=JobModuleType.AIR_IMPORT,
            branch=branch,
        ),
        module_type=JobModuleType.AIR_IMPORT,
        direction=TradeDirection.IMPORT,
        primary_customer=consignee,
        shipper=shipper,
        consignee=consignee,
        origin=origin or "",
        destination=destination or "",
        status=JobStatus.OPEN,
    )
    return job


def sync_job_status_from_hawb_status(*, job: Job, hawb_status: str) -> None:
    """Advance Job status when HAWB progresses; never downgrade."""
    if job.status in (JobStatus.CANCELLED, JobStatus.CLOSED, JobStatus.COMPLETED):
        return

    if hawb_status == AirImportHAWBStatus.DELIVERED:
        job.status = JobStatus.COMPLETED
        job.save(update_fields=["status", "updated_at"])
        return

    if hawb_status == AirImportHAWBStatus.ARRIVED and job.status == JobStatus.OPEN:
        job.status = JobStatus.IN_PROGRESS
        job.save(update_fields=["status", "updated_at"])
