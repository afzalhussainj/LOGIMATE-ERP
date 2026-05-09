"""GD clearance lifecycle — Pending → Cleared only."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.custom_clearance.models import ClearanceStatusHistory, GoodsDeclaration, GoodsDeclarationStatus


def record_goods_declaration_cleared(*, gd: GoodsDeclaration, user, clearance_reference: str) -> GoodsDeclaration:
    if gd.status == GoodsDeclarationStatus.CLEARED:
        raise ValidationError("Goods declaration is already cleared.")
    ref = (clearance_reference or "").strip()
    if not ref:
        raise ValidationError({"clearance_reference": "Provide an internal clearance reference when marking cleared."})

    prev = gd.status
    gd.status = GoodsDeclarationStatus.CLEARED
    gd.clearance_reference = ref
    gd.cleared_at = timezone.now()
    gd.cleared_by = user
    gd.save(update_fields=["status", "clearance_reference", "cleared_at", "cleared_by", "updated_at"])

    ClearanceStatusHistory.objects.create(
        goods_declaration=gd,
        from_status=prev,
        to_status=GoodsDeclarationStatus.CLEARED,
        changed_by=user,
        notes=f"Recorded clearance reference {ref}. System does not file customs electronically.",
    )
    return gd


def revert_goods_declaration_pending(*, gd: GoodsDeclaration, user, notes: str = "") -> GoodsDeclaration:
    """Operational undo — rare; logged."""

    if gd.status != GoodsDeclarationStatus.CLEARED:
        raise ValidationError("Only cleared declarations can be reverted to pending.")

    prev = gd.status
    gd.status = GoodsDeclarationStatus.PENDING
    gd.clearance_reference = ""
    gd.cleared_at = None
    gd.cleared_by = None
    gd.save(
        update_fields=[
            "status",
            "clearance_reference",
            "cleared_at",
            "cleared_by",
            "updated_at",
        ]
    )
    ClearanceStatusHistory.objects.create(
        goods_declaration=gd,
        from_status=prev,
        to_status=GoodsDeclarationStatus.PENDING,
        changed_by=user,
        notes=(notes or "Reverted to pending.")[:512],
    )
    return gd
