"""Atomic stock mutations + immutable movements."""

from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.foundation.models import JobModuleType
from apps.warehouse.models import (
    WarehouseAdjustment,
    WarehouseAdjustmentDirection,
    WarehouseDamageLoss,
    WarehouseDocumentStatus,
    WarehouseInward,
    WarehouseInwardLine,
    WarehouseItem,
    WarehouseMovement,
    WarehouseMovementKind,
    WarehouseMovementReferenceKind,
    WarehouseOutward,
    WarehouseOutwardLine,
    WarehouseStockBalance,
    WarehouseTransfer,
)


def _ensure_wh_job(job) -> None:
    if job.module_type != JobModuleType.WAREHOUSE:
        raise ValidationError("Warehouse operations require a warehouse module job.")


def sync_remaining(bal: WarehouseStockBalance) -> None:
    """MVP: remaining tracks salvable balance same as available."""

    bal.quantity_remaining = bal.quantity_available


def assert_balance_invariants(bal: WarehouseStockBalance) -> None:
    if bal.quantity_total < 0 or bal.quantity_available < 0 or bal.quantity_remaining < 0:
        raise ValidationError("Stock quantities cannot be negative.")
    if bal.quantity_available > bal.quantity_total:
        raise ValidationError("quantity_available cannot exceed quantity_total.")
    if bal.quantity_remaining > bal.quantity_total:
        raise ValidationError("quantity_remaining cannot exceed quantity_total.")


def next_item_sequence(*, tenant_id: int, job_id: int) -> int:
    agg = WarehouseItem.objects.filter(tenant_id=tenant_id, job_id=job_id).aggregate(m=Max("sequence_no"))
    return int(agg["m"] or 0) + 1


def get_or_create_balance_for_update(
    *,
    tenant_id: int,
    job_id: int,
    item_id: int,
    location_id: int,
) -> WarehouseStockBalance:
    bal, _created = WarehouseStockBalance.objects.select_for_update().get_or_create(
        tenant_id=tenant_id,
        job_id=job_id,
        warehouse_item_id=item_id,
        location_id=location_id,
        defaults={
            "quantity_total": Decimal("0"),
            "quantity_available": Decimal("0"),
            "quantity_remaining": Decimal("0"),
        },
    )
    return bal


def _record_movement(
    *,
    tenant_id: int,
    job_id: int,
    item_id: int,
    kind: str,
    quantity: Decimal,
    location_from_id: int | None,
    location_to_id: int | None,
    reference_kind: str,
    reference_id: int,
    notes: str = "",
) -> WarehouseMovement:
    return WarehouseMovement.objects.create(
        tenant_id=tenant_id,
        job_id=job_id,
        warehouse_item_id=item_id,
        kind=kind,
        quantity=quantity,
        location_from_id=location_from_id,
        location_to_id=location_to_id,
        reference_kind=reference_kind,
        reference_id=reference_id,
        notes=notes[:512],
    )


def apply_inward_line_stock(*, line: WarehouseInwardLine, reference_pk: int | None = None) -> None:
    inward = line.inward
    _ensure_wh_job(inward.job)
    qty = line.quantity
    if qty <= 0:
        raise ValidationError({"quantity": "Invalid quantity."})

    bal = get_or_create_balance_for_update(
        tenant_id=inward.tenant_id,
        job_id=inward.job_id,
        item_id=line.warehouse_item_id,
        location_id=line.location_id,
    )
    bal.quantity_total += qty
    bal.quantity_available += qty
    sync_remaining(bal)
    assert_balance_invariants(bal)
    bal.save(update_fields=["quantity_total", "quantity_available", "quantity_remaining", "updated_at"])

    _record_movement(
        tenant_id=inward.tenant_id,
        job_id=inward.job_id,
        item_id=line.warehouse_item_id,
        kind=WarehouseMovementKind.INWARD,
        quantity=qty,
        location_from_id=None,
        location_to_id=line.location_id,
        reference_kind=WarehouseMovementReferenceKind.INWARD_LINE,
        reference_id=reference_pk or line.pk,
        notes=f"Inward {inward.inward_no}",
    )


def post_inward(*, inward: WarehouseInward, user) -> WarehouseInward:
    _ensure_wh_job(inward.job)
    if inward.status == WarehouseDocumentStatus.POSTED:
        raise ValidationError("Inward is already posted.")

    with transaction.atomic():
        locked = WarehouseInward.objects.select_for_update().get(pk=inward.pk)
        if locked.status == WarehouseDocumentStatus.POSTED:
            raise ValidationError("Inward is already posted.")
        lines = list(locked.lines.select_related("warehouse_item", "location"))
        if not lines:
            raise ValidationError("Add at least one line before posting.")

        for ln in lines:
            apply_inward_line_stock(line=ln, reference_pk=ln.pk)

        locked.status = WarehouseDocumentStatus.POSTED
        locked.posted_at = timezone.now()
        locked.posted_by = user
        locked.save(update_fields=["status", "posted_at", "posted_by", "updated_at"])

    return locked


def apply_outward_line_stock(*, line: WarehouseOutwardLine) -> None:
    outward = line.outward
    _ensure_wh_job(outward.job)
    qty = line.quantity

    bal = get_or_create_balance_for_update(
        tenant_id=outward.tenant_id,
        job_id=outward.job_id,
        item_id=line.warehouse_item_id,
        location_id=line.location_id,
    )

    if bal.quantity_available < qty:
        raise ValidationError(
            {"quantity": f"Cannot release {qty}: only {bal.quantity_available} available at this location."}
        )

    bal.quantity_total -= qty
    bal.quantity_available -= qty
    sync_remaining(bal)
    assert_balance_invariants(bal)
    bal.save(update_fields=["quantity_total", "quantity_available", "quantity_remaining", "updated_at"])

    _record_movement(
        tenant_id=outward.tenant_id,
        job_id=outward.job_id,
        item_id=line.warehouse_item_id,
        kind=WarehouseMovementKind.OUTWARD,
        quantity=qty,
        location_from_id=line.location_id,
        location_to_id=None,
        reference_kind=WarehouseMovementReferenceKind.OUTWARD_LINE,
        reference_id=line.pk,
        notes=f"Outward {outward.outward_no}",
    )


def post_outward(*, outward: WarehouseOutward, user) -> WarehouseOutward:
    _ensure_wh_job(outward.job)
    if outward.status == WarehouseDocumentStatus.POSTED:
        raise ValidationError("Outward is already posted.")

    with transaction.atomic():
        locked = WarehouseOutward.objects.select_for_update().get(pk=outward.pk)
        if locked.status == WarehouseDocumentStatus.POSTED:
            raise ValidationError("Outward is already posted.")
        lines = list(locked.lines.select_related("warehouse_item", "location"))
        if not lines:
            raise ValidationError("Add at least one line before posting.")

        for ln in lines:
            apply_outward_line_stock(line=ln)

        locked.status = WarehouseDocumentStatus.POSTED
        locked.posted_at = timezone.now()
        locked.posted_by = user
        locked.save(update_fields=["status", "posted_at", "posted_by", "updated_at"])

    return locked


def execute_transfer(*, transfer: WarehouseTransfer) -> WarehouseTransfer:
    _ensure_wh_job(transfer.job)
    qty = transfer.quantity
    if qty <= 0:
        raise ValidationError({"quantity": "Invalid quantity."})

    with transaction.atomic():
        tf = WarehouseTransfer.objects.select_for_update().get(pk=transfer.pk)
        src = get_or_create_balance_for_update(
            tenant_id=tf.tenant_id,
            job_id=tf.job_id,
            item_id=tf.warehouse_item_id,
            location_id=tf.from_location_id,
        )
        if src.quantity_available < qty:
            raise ValidationError(
                {"quantity": f"Cannot transfer {qty}: only {src.quantity_available} available at source."}
            )

        src.quantity_total -= qty
        src.quantity_available -= qty
        sync_remaining(src)
        assert_balance_invariants(src)
        src.save(update_fields=["quantity_total", "quantity_available", "quantity_remaining", "updated_at"])

        dst = get_or_create_balance_for_update(
            tenant_id=tf.tenant_id,
            job_id=tf.job_id,
            item_id=tf.warehouse_item_id,
            location_id=tf.to_location_id,
        )
        dst.quantity_total += qty
        dst.quantity_available += qty
        sync_remaining(dst)
        assert_balance_invariants(dst)
        dst.save(update_fields=["quantity_total", "quantity_available", "quantity_remaining", "updated_at"])

        _record_movement(
            tenant_id=tf.tenant_id,
            job_id=tf.job_id,
            item_id=tf.warehouse_item_id,
            kind=WarehouseMovementKind.TRANSFER_OUT,
            quantity=qty,
            location_from_id=tf.from_location_id,
            location_to_id=None,
            reference_kind=WarehouseMovementReferenceKind.TRANSFER,
            reference_id=tf.pk,
            notes="Transfer out",
        )
        _record_movement(
            tenant_id=tf.tenant_id,
            job_id=tf.job_id,
            item_id=tf.warehouse_item_id,
            kind=WarehouseMovementKind.TRANSFER_IN,
            quantity=qty,
            location_from_id=None,
            location_to_id=tf.to_location_id,
            reference_kind=WarehouseMovementReferenceKind.TRANSFER,
            reference_id=tf.pk,
            notes="Transfer in",
        )

    return tf


def apply_damage_loss(*, record: WarehouseDamageLoss, user) -> WarehouseDamageLoss:
    _ensure_wh_job(record.job)
    qty = record.quantity

    with transaction.atomic():
        dl = WarehouseDamageLoss.objects.select_for_update().get(pk=record.pk)
        bal = get_or_create_balance_for_update(
            tenant_id=dl.tenant_id,
            job_id=dl.job_id,
            item_id=dl.warehouse_item_id,
            location_id=dl.location_id,
        )
        if bal.quantity_available < qty:
            raise ValidationError({"quantity": "Insufficient available stock for damage/loss."})

        bal.quantity_total -= qty
        bal.quantity_available -= qty
        sync_remaining(bal)
        assert_balance_invariants(bal)
        bal.save(update_fields=["quantity_total", "quantity_available", "quantity_remaining", "updated_at"])

        if user.is_authenticated:
            dl.recorded_by = user
            dl.save(update_fields=["recorded_by", "updated_at"])

        _record_movement(
            tenant_id=dl.tenant_id,
            job_id=dl.job_id,
            item_id=dl.warehouse_item_id,
            kind=WarehouseMovementKind.DAMAGE_LOSS,
            quantity=qty,
            location_from_id=dl.location_id,
            location_to_id=None,
            reference_kind=WarehouseMovementReferenceKind.DAMAGE_LOSS,
            reference_id=dl.pk,
            notes=(dl.kind + " " + (dl.remarks or ""))[:512],
        )

    return dl


def apply_adjustment(*, adjustment: WarehouseAdjustment, user) -> WarehouseAdjustment:
    _ensure_wh_job(adjustment.job)
    qty = adjustment.quantity
    direction = adjustment.direction

    with transaction.atomic():
        adj = WarehouseAdjustment.objects.select_for_update().get(pk=adjustment.pk)
        bal = get_or_create_balance_for_update(
            tenant_id=adj.tenant_id,
            job_id=adj.job_id,
            item_id=adj.warehouse_item_id,
            location_id=adj.location_id,
        )

        if direction == WarehouseAdjustmentDirection.INCREASE:
            bal.quantity_total += qty
            bal.quantity_available += qty
            sync_remaining(bal)
            mk = WarehouseMovementKind.ADJUSTMENT_UP
        else:
            if bal.quantity_available < qty:
                raise ValidationError({"quantity": "Cannot decrease below available quantity."})
            bal.quantity_total -= qty
            bal.quantity_available -= qty
            sync_remaining(bal)
            mk = WarehouseMovementKind.ADJUSTMENT_DOWN

        assert_balance_invariants(bal)
        bal.save(update_fields=["quantity_total", "quantity_available", "quantity_remaining", "updated_at"])

        if user.is_authenticated:
            adj.created_by = user
            adj.save(update_fields=["created_by", "updated_at"])

        _record_movement(
            tenant_id=adj.tenant_id,
            job_id=adj.job_id,
            item_id=adj.warehouse_item_id,
            kind=mk,
            quantity=qty,
            location_from_id=adj.location_id if direction == WarehouseAdjustmentDirection.DECREASE else None,
            location_to_id=adj.location_id if direction == WarehouseAdjustmentDirection.INCREASE else None,
            reference_kind=WarehouseMovementReferenceKind.ADJUSTMENT,
            reference_id=adj.pk,
            notes=(adj.reason or "")[:512],
        )

    return adj
