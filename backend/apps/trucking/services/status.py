"""Trip status lifecycle — linear progression only."""

from __future__ import annotations

from django.core.exceptions import ValidationError

from apps.trucking.models import TRIP_STATUS_ORDER, TruckingTrip, trip_status_rank


def validate_transition(*, trip: TruckingTrip, new_status: str) -> None:
    if new_status not in TRIP_STATUS_ORDER:
        raise ValidationError({"status": "Invalid trip status."})
    cur = trip.status
    if cur == new_status:
        return
    r_old = trip_status_rank(cur)
    r_new = trip_status_rank(new_status)
    if r_new != r_old + 1:
        raise ValidationError(
            {"status": f"Invalid transition from {cur} to {new_status}. Follow: {' → '.join(TRIP_STATUS_ORDER)}."}
        )


def apply_transition(*, trip: TruckingTrip, new_status: str, user, note: str = "") -> TruckingTrip:
    from apps.trucking.models import TruckingTripStatusHistory

    validate_transition(trip=trip, new_status=new_status)
    old = trip.status
    if old == new_status:
        return trip
    trip.status = new_status
    trip.save(update_fields=["status", "updated_at"])
    TruckingTripStatusHistory.objects.create(
        trip=trip,
        from_status=old,
        to_status=new_status,
        changed_by=user if getattr(user, "is_authenticated", False) else None,
        note=(note or "")[:512],
    )
    return trip
