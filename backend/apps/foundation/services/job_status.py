"""Job status transitions with history rows."""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.common.exceptions import TenantIsolationViolation
from apps.foundation.models import Job, JobStatus, JobStatusHistory

if TYPE_CHECKING:
    from apps.members.models import User


_ALLOWED = {
    JobStatus.DRAFT: {JobStatus.OPEN, JobStatus.CANCELLED},
    JobStatus.OPEN: {JobStatus.IN_PROGRESS, JobStatus.CANCELLED},
    JobStatus.IN_PROGRESS: {JobStatus.COMPLETED, JobStatus.CANCELLED},
    JobStatus.COMPLETED: {JobStatus.CLOSED},
    JobStatus.CLOSED: set(),
    JobStatus.CANCELLED: set(),
}


def transition_job_status(
    *,
    job: Job,
    to_status: str,
    user: User | None,
    tenant_id: int,
    note: str = "",
) -> Job:
    """Validate and apply a status change; append JobStatusHistory."""
    if job.tenant_id != tenant_id:
        raise TenantIsolationViolation()

    current = job.status
    if current == to_status:
        return job

    allowed = _ALLOWED.get(current, set())
    if to_status not in allowed:
        raise ValidationError(
            {"status": f"Cannot transition from {current} to {to_status}."},
            code="invalid_status_transition",
        )

    with transaction.atomic():
        job.status = to_status
        update_fields = ["status", "updated_at"]

        if to_status == JobStatus.OPEN and job.opened_at is None:
            job.opened_at = timezone.now()
            update_fields.append("opened_at")
        if to_status == JobStatus.CLOSED:
            job.closed_at = timezone.now()
            update_fields.append("closed_at")

        job.save(update_fields=update_fields)

        JobStatusHistory.objects.create(
            job=job,
            from_status=current,
            to_status=to_status,
            changed_by=user,
            note=note[:512] if note else "",
        )

    return job
