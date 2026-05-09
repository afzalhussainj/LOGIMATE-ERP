"""Strict single-step container lifecycle transitions."""

from __future__ import annotations

from django.core.exceptions import ValidationError

from apps.sea_import.models import (
    CONTAINER_STATUS_ORDER,
    SeaImportContainer,
    SeaImportContainerStatusHistory,
)


def transition_container_status(
    *,
    container: SeaImportContainer,
    to_status: str,
    user,
    note: str = "",
) -> SeaImportContainer:
    old = container.status
    if old == to_status:
        return container

    try:
        old_i = CONTAINER_STATUS_ORDER.index(old)
        new_i = CONTAINER_STATUS_ORDER.index(to_status)
    except ValueError:
        raise ValidationError({"status": "Invalid container status."})

    if new_i != old_i + 1:
        raise ValidationError(
            {"status": f"Can only advance one step at a time ({old} → next in sequence)."}
        )

    container.status = to_status
    container.save(update_fields=["status", "updated_at"])
    SeaImportContainerStatusHistory.objects.create(
        container=container,
        from_status=old,
        to_status=to_status,
        changed_by=user if getattr(user, "is_authenticated", False) else None,
        note=note[:512],
    )
    return container
