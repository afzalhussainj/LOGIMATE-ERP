"""Strict booking and container status transitions."""

from __future__ import annotations

from django.core.exceptions import ValidationError

from apps.sea_export.models import (
    BOOKING_STATUS_FLOW,
    CONTAINER_STATUS_ORDER,
    SeaExportBooking,
    SeaExportContainer,
)


def transition_booking_status(booking: SeaExportBooking, to_status: str) -> SeaExportBooking:
    old = booking.status
    if old == to_status:
        return booking
    try:
        i_old = BOOKING_STATUS_FLOW.index(old)
        i_new = BOOKING_STATUS_FLOW.index(to_status)
    except ValueError:
        raise ValidationError({"status": "Invalid booking status."})
    if i_new != i_old + 1:
        raise ValidationError({"status": "Advance one stage at a time."})
    booking.status = to_status
    booking.save(update_fields=["status", "updated_at"])
    return booking


def transition_container_status(container: SeaExportContainer, to_status: str) -> SeaExportContainer:
    old = container.status
    if old == to_status:
        return container
    try:
        i_old = CONTAINER_STATUS_ORDER.index(old)
        i_new = CONTAINER_STATUS_ORDER.index(to_status)
    except ValueError:
        raise ValidationError({"status": "Invalid container status."})
    if i_new != i_old + 1:
        raise ValidationError({"status": "Advance one milestone at a time."})
    container.status = to_status
    container.save(update_fields=["status", "updated_at"])
    return container
