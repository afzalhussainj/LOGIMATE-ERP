"""Air Export: planning-to-execution MAWB/HAWB, documents, commission."""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Job, JobModuleType, Party, TradeDirection
from apps.tenants.models import Tenant


class AirExportMAWBStatus(models.TextChoices):
    SHIPMENT_READY = "shipment_ready", "Shipment ready"
    MAWB_RECEIVED = "mawb_received", "MAWB received"
    BOOKED = "booked", "Booked / HAWBs linked"
    SHIPPED = "shipped", "Shipped"
    COMPLETED = "completed", "Completed"


class AirExportHAWBStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    BOOKED = "booked", "Booked / HAWB created"
    SHIPPED = "shipped", "Shipped"
    COMPLETED = "completed", "Completed"


class AirExportDocumentKind(models.TextChoices):
    HAWB = "hawb", "House airway bill"
    MAWB = "mawb", "Master airway bill"
    MANIFEST = "manifest", "Cargo manifest"
    SHIPMENT_DETAILS = "shipment_details", "Shipment details print"
    PRE_ALERT = "pre_alert", "Pre-alert statement"


class CommissionBasis(models.TextChoices):
    REVENUE_PERCENT = "revenue_pct", "Percentage of revenue"
    PROFIT_PERCENT = "profit_pct", "Percentage of gross profit"
    FIXED_PERCENT = "fixed_pct", "Fixed percentage (of revenue)"
    FIXED_AMOUNT = "fixed_amount", "Fixed amount"


class AirExportMAWB(TimestampedModel):
    """Master airway bill under an existing export job."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_export_mawbs")
    job = models.ForeignKey(
        Job,
        on_delete=models.PROTECT,
        related_name="air_export_mawbs",
    )
    airline = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="air_export_mawbs_as_airline",
        null=True,
        blank=True,
    )
    mawb_no = models.CharField(max_length=32, db_index=True)
    flight_no = models.CharField(max_length=64, blank=True)
    departure_date = models.DateField(null=True, blank=True, db_index=True)
    origin = models.CharField(max_length=512, blank=True)
    destination = models.CharField(max_length=512, blank=True)
    total_weight = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    total_pieces = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=AirExportMAWBStatus.choices,
        default=AirExportMAWBStatus.SHIPMENT_READY,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "air_export_mawbs"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "mawb_no"], name="uniq_air_export_mawb_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "departure_date"]),
            models.Index(fields=["tenant", "job"]),
        ]

    def clean(self) -> None:
        if self.job_id:
            if self.job.tenant_id != self.tenant_id:
                raise ValidationError({"job": "Job must belong to the same tenant."})
            if self.job.module_type != JobModuleType.AIR_EXPORT:
                raise ValidationError({"job": "Job must be an Air Export job."})
            if self.job.direction != TradeDirection.EXPORT:
                raise ValidationError({"job": "Job direction must be export."})
        if self.airline_id and self.airline.tenant_id != self.tenant_id:
            raise ValidationError({"airline": "Airline party must belong to the same tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirExportHAWB(TimestampedModel):
    """House airway bill — uses an existing export job (manual planning)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_export_hawbs")
    mawb = models.ForeignKey(AirExportMAWB, on_delete=models.CASCADE, related_name="hawbs")
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="air_export_hawb",
    )
    hawb_no = models.CharField(max_length=32, db_index=True)
    shipper = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_export_hawbs_as_shipper",
    )
    consignee = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="air_export_hawbs_as_consignee",
    )
    weight = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    pieces = models.PositiveIntegerField(null=True, blank=True)
    cargo_details = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=32,
        choices=AirExportHAWBStatus.choices,
        default=AirExportHAWBStatus.DRAFT,
        db_index=True,
    )

    class Meta:
        db_table = "air_export_hawbs"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "hawb_no"], name="uniq_air_export_hawb_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "mawb", "status"]),
        ]

    def clean(self) -> None:
        if self.mawb_id and self.mawb.tenant_id != self.tenant_id:
            raise ValidationError({"mawb": "MAWB must belong to the same tenant."})
        for label, party in (("consignee", self.consignee), ("shipper", self.shipper)):
            if party and party.tenant_id != self.tenant_id:
                raise ValidationError({label: "Party must belong to the same tenant."})
        if self.job_id:
            if self.job.tenant_id != self.tenant_id:
                raise ValidationError({"job": "Job must belong to the same tenant."})
            if self.job.module_type != JobModuleType.AIR_EXPORT:
                raise ValidationError({"job": "Job must be an Air Export job."})
            if self.job.direction != TradeDirection.EXPORT:
                raise ValidationError({"job": "Job direction must be export."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirExportStatusHistory(TimestampedModel):
    """Timeline for MAWB or HAWB status changes."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_export_status_history")
    mawb = models.ForeignKey(
        AirExportMAWB,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="status_history",
    )
    hawb = models.ForeignKey(
        AirExportHAWB,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=64)
    to_status = models.CharField(max_length=64)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_export_status_changes",
    )
    note = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "air_export_status_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "mawb", "created_at"]),
            models.Index(fields=["tenant", "hawb", "created_at"]),
        ]

    def clean(self) -> None:
        if not self.mawb_id and not self.hawb_id:
            raise ValidationError("Link history to a MAWB or HAWB.")
        if self.mawb_id and self.mawb.tenant_id != self.tenant_id:
            raise ValidationError({"mawb": "Invalid MAWB."})
        if self.hawb_id and self.hawb.tenant_id != self.tenant_id:
            raise ValidationError({"hawb": "Invalid HAWB."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirExportDocumentLog(TimestampedModel):
    """Record of generated printable documents."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_export_document_logs")
    kind = models.CharField(max_length=32, choices=AirExportDocumentKind.choices, db_index=True)
    mawb = models.ForeignKey(
        AirExportMAWB,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="document_logs",
    )
    hawb = models.ForeignKey(
        AirExportHAWB,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="document_logs",
    )
    title = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_export_documents_logged",
    )

    class Meta:
        db_table = "air_export_document_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "kind", "created_at"]),
        ]

    def clean(self) -> None:
        if not self.mawb_id and not self.hawb_id:
            raise ValidationError("Link log to a MAWB or HAWB.")

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirExportCommissionRule(TimestampedModel):
    """Configurable salesperson commission (applied to job profitability)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_export_commission_rules")
    name = models.CharField(max_length=128)
    basis = models.CharField(max_length=32, choices=CommissionBasis.choices, db_index=True)
    percent_rate = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Used when basis is a percentage type.",
    )
    fixed_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "air_export_commission_rules"
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
        ]

    def clean(self) -> None:
        if self.basis in (
            CommissionBasis.REVENUE_PERCENT,
            CommissionBasis.PROFIT_PERCENT,
            CommissionBasis.FIXED_PERCENT,
        ):
            if self.percent_rate is None or self.percent_rate < 0:
                raise ValidationError({"percent_rate": "Valid non-negative percent required."})
        if self.basis == CommissionBasis.FIXED_AMOUNT:
            if self.fixed_amount is None or self.fixed_amount < 0:
                raise ValidationError({"fixed_amount": "Valid non-negative fixed amount required."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirExportCommissionRecord(TimestampedModel):
    """Stored commission calculation snapshot (optional audit)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_export_commission_records")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="air_export_commission_records")
    hawb = models.ForeignKey(
        AirExportHAWB,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="commission_records",
    )
    rule = models.ForeignKey(
        AirExportCommissionRule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="records",
    )
    salesperson = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_export_commissions",
    )
    revenue_base = models.DecimalField(max_digits=18, decimal_places=2)
    profit_base = models.DecimalField(max_digits=18, decimal_places=2)
    commission_amount = models.DecimalField(max_digits=18, decimal_places=2)
    basis_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "air_export_commission_records"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "job", "created_at"]),
        ]
