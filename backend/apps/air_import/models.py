"""Air Import: MAWB/HAWB registration, jobs, documents, status history."""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Job, Party
from apps.tenants.models import Tenant


class AirImportHAWBStatus(models.TextChoices):
    """Normalized lifecycle for house airway bills."""

    CREATED = "created", "Created / Received"
    ARRIVED = "arrived", "Arrived / Cleared"
    DELIVERED = "delivered", "Delivered"


class AirImportDeliveryOrderStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ISSUED = "issued", "Issued"
    CANCELLED = "cancelled", "Cancelled"


class AirImportMAWB(TimestampedModel):
    """Master airway bill — groups multiple HAWBs."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_import_mawbs")
    airline = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="air_import_mawbs_as_airline",
        null=True,
        blank=True,
    )
    mawb_no = models.CharField(max_length=32, db_index=True)
    flight_no = models.CharField(max_length=64, blank=True)
    arrival_date = models.DateField(null=True, blank=True, db_index=True)
    total_weight = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    total_pieces = models.PositiveIntegerField(null=True, blank=True)
    origin = models.CharField(max_length=512, blank=True)
    destination = models.CharField(max_length=512, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "air_import_mawbs"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "mawb_no"], name="uniq_air_import_mawb_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "arrival_date"]),
        ]

    def clean(self) -> None:
        if self.airline_id and self.airline.tenant_id != self.tenant_id:
            raise ValidationError({"airline": "Airline party must belong to the same tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirImportHAWB(TimestampedModel):
    """House airway bill — one job per HAWB (expenses/invoices per HAWB)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_import_hawbs")
    mawb = models.ForeignKey(AirImportMAWB, on_delete=models.CASCADE, related_name="hawbs")
    hawb_no = models.CharField(max_length=32, db_index=True)
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="air_import_hawb",
    )
    consignee = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="air_import_hawbs_as_consignee",
    )
    shipper = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_import_hawbs_as_shipper",
    )
    weight = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    pieces = models.PositiveIntegerField(null=True, blank=True)
    cargo_details = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=32,
        choices=AirImportHAWBStatus.choices,
        default=AirImportHAWBStatus.CREATED,
        db_index=True,
    )

    class Meta:
        db_table = "air_import_hawbs"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "hawb_no"], name="uniq_air_import_hawb_no_per_tenant"),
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
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to the same tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirImportDeliveryOrder(TimestampedModel):
    """Delivery order linked to HAWB / consignee."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_import_delivery_orders")
    hawb = models.ForeignKey(AirImportHAWB, on_delete=models.CASCADE, related_name="delivery_orders")
    do_number = models.CharField(max_length=64, db_index=True)
    status = models.CharField(
        max_length=16,
        choices=AirImportDeliveryOrderStatus.choices,
        default=AirImportDeliveryOrderStatus.DRAFT,
        db_index=True,
    )
    issued_at = models.DateTimeField(null=True, blank=True)
    delivery_instructions = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_import_delivery_orders_created",
    )

    class Meta:
        db_table = "air_import_delivery_orders"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "do_number"], name="uniq_air_import_do_number_per_tenant"),
        ]
        ordering = ["-created_at"]


class AirImportAmendment(TimestampedModel):
    """Amendment letter record with optional snapshot of prior values."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_import_amendments")
    mawb = models.ForeignKey(
        AirImportMAWB,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="amendments",
    )
    hawb = models.ForeignKey(
        AirImportHAWB,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="amendments",
    )
    amendment_no = models.CharField(max_length=64, db_index=True)
    subject = models.CharField(max_length=255)
    body = models.TextField()
    previous_snapshot = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_import_amendments_created",
    )

    class Meta:
        db_table = "air_import_amendments"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "amendment_no"], name="uniq_air_import_amendment_no_per_tenant"),
        ]
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "hawb", "created_at"]),
        ]

    def clean(self) -> None:
        if not self.mawb_id and not self.hawb_id:
            raise ValidationError("Link amendment to at least one MAWB or HAWB.")

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class AirImportStatusHistory(TimestampedModel):
    """HAWB-specific status transitions (separate from Job status history)."""

    hawb = models.ForeignKey(AirImportHAWB, on_delete=models.CASCADE, related_name="air_status_history")
    from_status = models.CharField(max_length=32, choices=AirImportHAWBStatus.choices)
    to_status = models.CharField(max_length=32, choices=AirImportHAWBStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="air_import_status_changes",
    )
    note = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "air_import_status_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["hawb", "created_at"]),
        ]


class AirImportDocumentSequenceKind(models.TextChoices):
    DELIVERY_ORDER = "delivery_order", "Delivery order"
    AMENDMENT = "amendment", "Amendment"


class AirImportSequence(TimestampedModel):
    """Per-tenant document numbering (calendar year)."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="air_import_sequences")
    kind = models.CharField(max_length=32, choices=AirImportDocumentSequenceKind.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "air_import_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "kind", "year"],
                name="uniq_air_import_seq_tenant_kind_year",
            ),
        ]
