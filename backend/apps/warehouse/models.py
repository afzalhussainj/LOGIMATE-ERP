"""Warehouse: inward/outward, balances, transfers, adjustments — job-linked."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Branch, Job, JobModuleType
from apps.tenants.models import Tenant


class WarehouseDocumentStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    POSTED = "posted", "Posted"


class WarehouseDamageLossKind(models.TextChoices):
    DAMAGE = "damage", "Damage"
    LOSS = "loss", "Loss"


class WarehouseAdjustmentDirection(models.TextChoices):
    INCREASE = "increase", "Increase"
    DECREASE = "decrease", "Decrease"


class WarehouseMovementKind(models.TextChoices):
    INWARD = "inward", "Inward"
    OUTWARD = "outward", "Outward"
    TRANSFER_OUT = "transfer_out", "Transfer out"
    TRANSFER_IN = "transfer_in", "Transfer in"
    DAMAGE_LOSS = "damage_loss", "Damage / loss"
    ADJUSTMENT_UP = "adjustment_up", "Adjustment increase"
    ADJUSTMENT_DOWN = "adjustment_down", "Adjustment decrease"


class WarehouseMovementReferenceKind(models.TextChoices):
    INWARD_LINE = "inward_line", "Inward line"
    OUTWARD_LINE = "outward_line", "Outward line"
    TRANSFER = "transfer", "Transfer"
    DAMAGE_LOSS = "damage_loss", "Damage loss"
    ADJUSTMENT = "adjustment", "Adjustment"


class WarehouseSequenceKind(models.TextChoices):
    INWARD = "inward", "Inward"
    OUTWARD = "outward", "Outward"


class WarehouseSequence(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_sequences")
    kind = models.CharField(max_length=16, choices=WarehouseSequenceKind.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "warehouse_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "kind", "year"],
                name="uniq_wh_seq_tenant_kind_year",
            ),
        ]


class WarehouseLocation(TimestampedModel):
    """Predefined bin / addressing."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_locations")
    location_code = models.CharField(max_length=64, db_index=True)
    rack = models.CharField(max_length=64, blank=True)
    zone = models.CharField(max_length=64, blank=True)
    area = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    max_weight_kg = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    max_cbm = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "warehouse_locations"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "location_code"], name="uniq_wh_location_code_per_tenant"),
        ]

    def clean(self) -> None:
        if not (self.location_code or "").strip():
            raise ValidationError({"location_code": "Location code is required."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseItem(TimestampedModel):
    """SKU/cargo line under a job (multiple items per job)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_items")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="warehouse_items")
    sequence_no = models.PositiveIntegerField(db_index=True)
    description = models.CharField(max_length=512)
    sku = models.CharField(max_length=128, blank=True, db_index=True)

    class Meta:
        db_table = "warehouse_items"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "job", "sequence_no"],
                name="uniq_wh_item_seq_per_job",
            ),
        ]
        ordering = ["job_id", "sequence_no"]

    def clean(self) -> None:
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != JobModuleType.WAREHOUSE:
            raise ValidationError({"job": "Job must be a warehouse module job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseStockBalance(TimestampedModel):
    """
    Per job/item/location balance.

    - quantity_total: physical units stored at this location.
    - quantity_available: units salvable / releasable (reduced by damage/loss).
    - quantity_remaining: units still on hand vs outbound commitments — MVP keeps equal to available after mutations.

    Invariant after mutations: 0 <= available <= total, 0 <= remaining <= total, typically remaining == available.
    """

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_stock_balances")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="warehouse_stock_balances")
    warehouse_item = models.ForeignKey(WarehouseItem, on_delete=models.CASCADE, related_name="stock_balances")
    location = models.ForeignKey(WarehouseLocation, on_delete=models.CASCADE, related_name="stock_balances")
    quantity_total = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0"))
    quantity_available = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0"))
    quantity_remaining = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal("0"))

    class Meta:
        db_table = "warehouse_stock_balances"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "warehouse_item", "location"],
                name="uniq_wh_stock_item_location",
            ),
        ]

    def clean(self) -> None:
        if self.job_id and self.warehouse_item_id and self.warehouse_item.job_id != self.job_id:
            raise ValidationError({"warehouse_item": "Item must belong to the same job."})
        if self.location_id and self.location.tenant_id != self.tenant_id:
            raise ValidationError({"location": "Location must belong to tenant."})
        if self.quantity_total < 0 or self.quantity_available < 0 or self.quantity_remaining < 0:
            raise ValidationError("Quantities cannot be negative.")
        if self.quantity_available > self.quantity_total:
            raise ValidationError({"quantity_available": "Cannot exceed quantity_total."})
        if self.quantity_remaining > self.quantity_total:
            raise ValidationError({"quantity_remaining": "Cannot exceed quantity_total."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseInward(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_inwards")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="warehouse_inwards")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warehouse_inwards",
    )
    bill_reference = models.CharField(max_length=128, blank=True, help_text="House/main AWB / BL reference.")
    inward_no = models.CharField(max_length=64, db_index=True)
    inward_date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=16,
        choices=WarehouseDocumentStatus.choices,
        default=WarehouseDocumentStatus.DRAFT,
        db_index=True,
    )
    notes = models.TextField(blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warehouse_inwards_posted",
    )

    class Meta:
        db_table = "warehouse_inwards"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "inward_no"], name="uniq_wh_inward_no_per_tenant"),
        ]

    def clean(self) -> None:
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != JobModuleType.WAREHOUSE:
            raise ValidationError({"job": "Job must be a warehouse module job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseInwardLine(TimestampedModel):
    inward = models.ForeignKey(WarehouseInward, on_delete=models.CASCADE, related_name="lines")
    warehouse_item = models.ForeignKey(
        WarehouseItem,
        on_delete=models.PROTECT,
        related_name="inward_lines",
    )
    item_description_snapshot = models.CharField(max_length=512, blank=True)
    packages = models.PositiveIntegerField(null=True, blank=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    weight_kg = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    cbm = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)
    location = models.ForeignKey(WarehouseLocation, on_delete=models.PROTECT, related_name="inward_lines")

    class Meta:
        db_table = "warehouse_inward_lines"
        ordering = ["id"]

    def clean(self) -> None:
        if self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be positive."})
        if self.inward_id and self.warehouse_item_id:
            if self.warehouse_item.tenant_id != self.inward.tenant_id:
                raise ValidationError({"warehouse_item": "Item tenant mismatch."})
            if self.warehouse_item.job_id != self.inward.job_id:
                raise ValidationError({"warehouse_item": "Item must match inward job."})
        if self.location_id and self.inward_id and self.location.tenant_id != self.inward.tenant_id:
            raise ValidationError({"location": "Location must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseOutward(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_outwards")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="warehouse_outwards")
    outward_no = models.CharField(max_length=64, db_index=True)
    outward_date = models.DateField(db_index=True)
    status = models.CharField(
        max_length=16,
        choices=WarehouseDocumentStatus.choices,
        default=WarehouseDocumentStatus.DRAFT,
        db_index=True,
    )
    notes = models.TextField(blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warehouse_outwards_posted",
    )

    class Meta:
        db_table = "warehouse_outwards"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "outward_no"], name="uniq_wh_outward_no_per_tenant"),
        ]

    def clean(self) -> None:
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != JobModuleType.WAREHOUSE:
            raise ValidationError({"job": "Job must be a warehouse module job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseOutwardLine(TimestampedModel):
    outward = models.ForeignKey(WarehouseOutward, on_delete=models.CASCADE, related_name="lines")
    warehouse_item = models.ForeignKey(WarehouseItem, on_delete=models.PROTECT, related_name="outward_lines")
    location = models.ForeignKey(WarehouseLocation, on_delete=models.PROTECT, related_name="outward_lines")
    quantity = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        db_table = "warehouse_outward_lines"
        ordering = ["id"]

    def clean(self) -> None:
        if self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be positive."})
        if self.outward_id and self.warehouse_item_id and self.warehouse_item.job_id != self.outward.job_id:
            raise ValidationError({"warehouse_item": "Item must match outward job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseTransfer(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_transfers")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="warehouse_transfers")
    warehouse_item = models.ForeignKey(WarehouseItem, on_delete=models.PROTECT, related_name="transfers")
    from_location = models.ForeignKey(
        WarehouseLocation,
        on_delete=models.PROTECT,
        related_name="transfers_from",
    )
    to_location = models.ForeignKey(
        WarehouseLocation,
        on_delete=models.PROTECT,
        related_name="transfers_to",
    )
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    transfer_date = models.DateField(db_index=True)
    reference_no = models.CharField(max_length=64, blank=True)

    class Meta:
        db_table = "warehouse_transfers"

    def clean(self) -> None:
        if self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be positive."})
        if self.from_location_id == self.to_location_id:
            raise ValidationError({"to_location": "Transfer requires distinct locations."})
        if self.job_id and self.warehouse_item_id and self.warehouse_item.job_id != self.job_id:
            raise ValidationError({"warehouse_item": "Item must match job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseDamageLoss(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_damage_losses")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="warehouse_damage_losses")
    warehouse_item = models.ForeignKey(WarehouseItem, on_delete=models.PROTECT, related_name="damage_losses")
    location = models.ForeignKey(WarehouseLocation, on_delete=models.PROTECT, related_name="damage_losses")
    kind = models.CharField(max_length=16, choices=WarehouseDamageLossKind.choices, default=WarehouseDamageLossKind.DAMAGE)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    remarks = models.TextField(blank=True)
    recorded_date = models.DateField(db_index=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warehouse_damage_losses_recorded",
    )

    class Meta:
        db_table = "warehouse_damage_losses"

    def clean(self) -> None:
        if self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be positive."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseAdjustment(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_adjustments")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="warehouse_adjustments")
    warehouse_item = models.ForeignKey(WarehouseItem, on_delete=models.PROTECT, related_name="adjustments")
    location = models.ForeignKey(WarehouseLocation, on_delete=models.PROTECT, related_name="adjustments")
    direction = models.CharField(max_length=16, choices=WarehouseAdjustmentDirection.choices, db_index=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    reason = models.TextField()
    adjustment_date = models.DateField(db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warehouse_adjustments_created",
    )

    class Meta:
        db_table = "warehouse_adjustments"

    def clean(self) -> None:
        if self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be positive."})
        if not (self.reason or "").strip():
            raise ValidationError({"reason": "Reason is required for adjustments."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class WarehouseMovement(models.Model):
    """Immutable movement audit trail."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="warehouse_movements")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="warehouse_movements")
    warehouse_item = models.ForeignKey(WarehouseItem, on_delete=models.CASCADE, related_name="movements")
    kind = models.CharField(max_length=32, choices=WarehouseMovementKind.choices, db_index=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=4)
    location_from = models.ForeignKey(
        WarehouseLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="movement_from",
    )
    location_to = models.ForeignKey(
        WarehouseLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="movement_to",
    )
    reference_kind = models.CharField(max_length=32, choices=WarehouseMovementReferenceKind.choices)
    reference_id = models.PositiveBigIntegerField()
    notes = models.CharField(max_length=512, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "warehouse_movements"
        ordering = ["-created_at", "-id"]

    def save(self, *args, **kwargs) -> None:
        if self.pk is not None:
            raise ValidationError("WarehouseMovement rows are immutable.")
        super().save(*args, **kwargs)
