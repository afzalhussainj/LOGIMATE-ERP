"""Align foundation Job status with Air Export HAWB progress."""

from __future__ import annotations

from apps.air_export.models import AirExportHAWBStatus
from apps.foundation.models import Job, JobStatus


def sync_job_status_from_export_hawb(*, job: Job, hawb_status: str) -> None:
    if job.status in (JobStatus.CANCELLED, JobStatus.CLOSED):
        return

    if hawb_status == AirExportHAWBStatus.COMPLETED:
        job.status = JobStatus.COMPLETED
        job.save(update_fields=["status", "updated_at"])
        return

    if hawb_status in (AirExportHAWBStatus.BOOKED, AirExportHAWBStatus.SHIPPED):
        if job.status == JobStatus.DRAFT:
            job.status = JobStatus.OPEN
            job.save(update_fields=["status", "updated_at"])
        elif job.status == JobStatus.OPEN:
            job.status = JobStatus.IN_PROGRESS
            job.save(update_fields=["status", "updated_at"])
