"""Booking workflow stage advancement."""

from __future__ import annotations

from django.core.exceptions import ValidationError

from apps.sea_import.models import SeaImportBooking, SeaImportBookingWorkflow


def advance_booking_workflow(booking: SeaImportBooking) -> SeaImportBooking:
    """Advance one stage when prerequisites are met."""
    stage = booking.workflow_stage
    if stage == SeaImportBookingWorkflow.JOB_ASSIGNED:
        raise ValidationError({"workflow_stage": "Already at final stage."})

    if stage == SeaImportBookingWorkflow.BOOKING_CREATED:
        if not hasattr(booking, "mbl"):
            raise ValidationError({"workflow_stage": "Enter MBL before advancing."})
        booking.workflow_stage = SeaImportBookingWorkflow.MBL_ENTERED
        booking.save(update_fields=["workflow_stage", "updated_at"])
        return booking

    if stage == SeaImportBookingWorkflow.MBL_ENTERED:
        mbl = booking.mbl
        if not mbl.hbls.exists():
            raise ValidationError({"workflow_stage": "Create at least one HBL before advancing."})
        booking.workflow_stage = SeaImportBookingWorkflow.HBL_ENTERED
        booking.save(update_fields=["workflow_stage", "updated_at"])
        return booking

    if stage == SeaImportBookingWorkflow.HBL_ENTERED:
        if not booking.job_id:
            raise ValidationError({"workflow_stage": "Job is required."})
        booking.workflow_stage = SeaImportBookingWorkflow.JOB_ASSIGNED
        booking.save(update_fields=["workflow_stage", "updated_at"])
        return booking

    raise ValidationError({"workflow_stage": "Unknown workflow stage."})
