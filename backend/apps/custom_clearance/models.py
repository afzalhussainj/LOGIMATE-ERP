"""Custom clearance: Job Sheet + GD references, payments, costing — recording only (no filing)."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Branch, Job, JobModuleType
from apps.tenants.models import Tenant


class DutyCalculationMode(models.TextChoices):
    """Extension hook — automation plugs here later."""

    MANUAL = "manual", "Manual entry"


class GoodsDeclarationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    CLEARED = "cleared", "Cleared"


class ClearanceCostingLineKind(models.TextChoices):
    COST = "cost", "Cost"
    REVENUE = "revenue", "Revenue / selling"


class ClearanceJobSheet(TimestampedModel):
    """Core operational header — one sheet per foundation job (extended via multiple GDs on same job)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="clearance_job_sheets")
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="clearance_job_sheet",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clearance_job_sheets",
    )
    job_date = models.DateField(db_index=True)
    vessel_place = models.CharField(max_length=512, blank=True, help_text="Vessel / place of clearance context.")
    shipper_reference = models.CharField(max_length=128, blank=True)
    house_reference = models.CharField(max_length=128, blank=True, help_text="HAWB / house bill reference.")
    packages = models.PositiveIntegerField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    shipment_handled_by = models.CharField(max_length=255, blank=True)
    salesperson = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clearance_job_sheets_as_salesperson",
    )

    class Meta:
        db_table = "custom_clearance_job_sheets"

    def clean(self) -> None:
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != JobModuleType.CUSTOM_CLEARANCE:
            raise ValidationError({"job": "Job must be custom clearance."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})
        if self.salesperson_id and getattr(self.salesperson, "tenant_id", None) != self.tenant_id:
            raise ValidationError({"salesperson": "User must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class GoodsDeclaration(TimestampedModel):
    """Manual GD reference — not a transactional customs filing."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="goods_declarations")
    job_sheet = models.ForeignKey(
        ClearanceJobSheet,
        on_delete=models.CASCADE,
        related_name="goods_declarations",
    )
    gd_no = models.CharField(max_length=64, db_index=True)
    gd_date = models.DateField(db_index=True)
    form_e = models.CharField(max_length=64, blank=True)
    form_e_date = models.DateField(null=True, blank=True)
    commodity = models.TextField(blank=True)
    container_reference = models.CharField(max_length=128, blank=True)
    duty_calculation_mode = models.CharField(
        max_length=32,
        choices=DutyCalculationMode.choices,
        default=DutyCalculationMode.MANUAL,
        db_index=True,
    )
    duty_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    taxes_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    other_charges = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(
        max_length=16,
        choices=GoodsDeclarationStatus.choices,
        default=GoodsDeclarationStatus.PENDING,
        db_index=True,
    )
    clearance_reference = models.CharField(max_length=128, blank=True, help_text="Internal clearance reference when cleared.")
    cleared_at = models.DateTimeField(null=True, blank=True)
    cleared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="goods_declarations_cleared",
    )

    class Meta:
        db_table = "custom_clearance_goods_declarations"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "gd_no"], name="uniq_clearance_gd_no_per_tenant"),
        ]

    def clean(self) -> None:
        if self.job_sheet_id and self.job_sheet.tenant_id != self.tenant_id:
            raise ValidationError({"job_sheet": "Job sheet must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class GoodsDeclarationItem(TimestampedModel):
    goods_declaration = models.ForeignKey(
        GoodsDeclaration,
        on_delete=models.CASCADE,
        related_name="items",
    )
    description = models.CharField(max_length=512, blank=True)
    hs_code = models.CharField(max_length=32, blank=True, db_index=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    uom = models.CharField(max_length=32, blank=True, help_text="Unit of measure.")

    class Meta:
        db_table = "custom_clearance_goods_declaration_items"
        ordering = ["id"]


class DutyTaxOverrideLog(TimestampedModel):
    """Audit when duty/tax/charges are changed after initial save (authorization trail)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="duty_tax_override_logs")
    goods_declaration = models.ForeignKey(
        GoodsDeclaration,
        on_delete=models.CASCADE,
        related_name="duty_override_logs",
    )
    previous_duty_amount = models.DecimalField(max_digits=18, decimal_places=2)
    previous_taxes_amount = models.DecimalField(max_digits=18, decimal_places=2)
    previous_other_charges = models.DecimalField(max_digits=18, decimal_places=2)
    new_duty_amount = models.DecimalField(max_digits=18, decimal_places=2)
    new_taxes_amount = models.DecimalField(max_digits=18, decimal_places=2)
    new_other_charges = models.DecimalField(max_digits=18, decimal_places=2)
    reason = models.TextField()
    authorized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="duty_tax_overrides_authorized",
    )

    class Meta:
        db_table = "custom_clearance_duty_override_logs"
        ordering = ["-created_at"]


class ClearancePaymentChallan(TimestampedModel):
    goods_declaration = models.ForeignKey(
        GoodsDeclaration,
        on_delete=models.CASCADE,
        related_name="challans",
    )
    challan_no = models.CharField(max_length=64, db_index=True)
    bank_name = models.CharField(max_length=255, blank=True)
    payment_date = models.DateField(db_index=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)

    class Meta:
        db_table = "custom_clearance_payment_challans"
        ordering = ["-payment_date", "-id"]

    def clean(self) -> None:
        if self.amount <= 0:
            raise ValidationError({"amount": "Amount must be positive."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class ClearanceCostingLine(TimestampedModel):
    """Manual costing grid; extension-ready for posting bridge to opfinance."""

    job_sheet = models.ForeignKey(
        ClearanceJobSheet,
        on_delete=models.CASCADE,
        related_name="costing_lines",
    )
    goods_declaration = models.ForeignKey(
        GoodsDeclaration,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="costing_lines",
    )
    kind = models.CharField(max_length=16, choices=ClearanceCostingLineKind.choices, db_index=True)
    description = models.CharField(max_length=512, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)

    class Meta:
        db_table = "custom_clearance_costing_lines"
        ordering = ["id"]

    def clean(self) -> None:
        if self.job_sheet_id and self.goods_declaration_id:
            if self.goods_declaration.job_sheet_id != self.job_sheet_id:
                raise ValidationError({"goods_declaration": "GD must belong to the same job sheet."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class ClearanceStatusHistory(TimestampedModel):
    goods_declaration = models.ForeignKey(
        GoodsDeclaration,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=16, blank=True)
    to_status = models.CharField(max_length=16)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clearance_status_changes",
    )
    notes = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "custom_clearance_status_history"
        ordering = ["-created_at"]
