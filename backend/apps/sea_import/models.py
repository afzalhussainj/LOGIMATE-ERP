"""Sea Import: booking, MBL/HBL, containers, demurrage, delivery orders."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Branch, Job, Party
from apps.tenants.models import Tenant


class SeaImportSequenceKind(models.TextChoices):
    BOOKING = "booking", "Booking"
    DELIVERY_ORDER = "delivery_order", "Delivery order"


class SeaImportSequence(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_sequences")
    kind = models.CharField(max_length=32, choices=SeaImportSequenceKind.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "sea_import_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "kind", "year"],
                name="uniq_sea_import_seq_tenant_kind_year",
            ),
        ]


class SeaImportBookingWorkflow(models.TextChoices):
    BOOKING_CREATED = "booking_created", "Booking created"
    MBL_ENTERED = "mbl_entered", "MBL entered"
    HBL_ENTERED = "hbl_entered", "HBL entered"
    JOB_ASSIGNED = "job_assigned", "Job registered"


class SeaImportBooking(TimestampedModel):
    """One booking links exactly one foundation Job."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_bookings")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_import_bookings",
    )
    booking_no = models.CharField(max_length=64, db_index=True)
    booking_date = models.DateField(db_index=True)
    customer = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_import_bookings_as_customer",
    )
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="sea_import_booking",
    )
    shipment_details = models.JSONField(default=dict, blank=True)
    workflow_stage = models.CharField(
        max_length=32,
        choices=SeaImportBookingWorkflow.choices,
        default=SeaImportBookingWorkflow.BOOKING_CREATED,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "sea_import_bookings"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "booking_no"], name="uniq_sea_import_booking_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "booking_date"]),
        ]

    def clean(self) -> None:
        if self.customer_id and self.customer.tenant_id != self.tenant_id:
            raise ValidationError({"customer": "Party must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != "sea_import":
            raise ValidationError({"job": "Job must be a sea import job."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportPort(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_ports")
    code = models.CharField(max_length=16, db_index=True)
    name = models.CharField(max_length=255)
    country = models.CharField(max_length=2, blank=True, help_text="ISO 3166-1 alpha-2")

    class Meta:
        db_table = "sea_import_ports"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_sea_import_port_code_per_tenant"),
        ]

    def clean(self) -> None:
        pass

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportVessel(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_vessels")
    name = models.CharField(max_length=255, db_index=True)
    imo_number = models.CharField(max_length=32, blank=True, db_index=True)

    class Meta:
        db_table = "sea_import_vessels"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_sea_import_vessel_name_per_tenant"),
        ]

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportMBL(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_mbls")
    booking = models.OneToOneField(
        SeaImportBooking,
        on_delete=models.CASCADE,
        related_name="mbl",
    )
    mbl_no = models.CharField(max_length=64, db_index=True)
    shipping_line = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_import_mbls_as_carrier",
    )
    vessel = models.ForeignKey(
        SeaImportVessel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mbls",
    )
    voyage_no = models.CharField(max_length=64, blank=True)
    pol = models.ForeignKey(
        SeaImportPort,
        on_delete=models.PROTECT,
        related_name="mbls_as_pol",
    )
    pod = models.ForeignKey(
        SeaImportPort,
        on_delete=models.PROTECT,
        related_name="mbls_as_pod",
    )
    etd = models.DateField(null=True, blank=True)
    eta = models.DateField(null=True, blank=True, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "sea_import_mbls"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "mbl_no"], name="uniq_sea_import_mbl_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "eta"]),
        ]

    def clean(self) -> None:
        if self.booking_id and self.booking.tenant_id != self.tenant_id:
            raise ValidationError({"booking": "Booking must belong to tenant."})
        if self.shipping_line_id and self.shipping_line.tenant_id != self.tenant_id:
            raise ValidationError({"shipping_line": "Party must belong to tenant."})
        if self.pol_id and self.pol.tenant_id != self.tenant_id:
            raise ValidationError({"pol": "Port must belong to tenant."})
        if self.pod_id and self.pod.tenant_id != self.tenant_id:
            raise ValidationError({"pod": "Port must belong to tenant."})
        if self.vessel_id and self.vessel.tenant_id != self.tenant_id:
            raise ValidationError({"vessel": "Vessel must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportHBL(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_hbls")
    mbl = models.ForeignKey(SeaImportMBL, on_delete=models.CASCADE, related_name="hbls")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="sea_import_hbls")
    hbl_no = models.CharField(max_length=64, db_index=True)
    shipper = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_import_hbls_as_shipper",
    )
    consignee = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_import_hbls_as_consignee",
    )
    cargo_details = models.JSONField(default=dict, blank=True)
    gross_weight = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    packages = models.PositiveIntegerField(null=True, blank=True)
    arrival_acknowledged_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Manual arrival confirmation when no container tracking is used.",
    )

    class Meta:
        db_table = "sea_import_hbls"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "hbl_no"], name="uniq_sea_import_hbl_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "mbl", "created_at"]),
        ]

    def clean(self) -> None:
        if self.mbl_id and self.mbl.tenant_id != self.tenant_id:
            raise ValidationError({"mbl": "MBL must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        for label, party in (("shipper", self.shipper), ("consignee", self.consignee)):
            if party and party.tenant_id != self.tenant_id:
                raise ValidationError({label: "Party must belong to tenant."})
        if self.mbl_id and self.job_id:
            if self.job_id != self.mbl.booking.job_id:
                raise ValidationError({"job": "Must match the booking job linked to this MBL."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportContainerStatus(models.TextChoices):
    COLLECTED = "collected", "Collected"
    LOADED_SHIPPER = "loaded_shipper", "Loaded at shipper"
    LOADED_VESSEL = "loaded_vessel", "Loaded on vessel"
    ARRIVED = "arrived", "Arrived"
    DISCHARGED = "discharged", "Discharged"
    CLEARED = "cleared", "Cleared"
    SENT_CONSIGNEE = "sent_consignee", "Sent to consignee"
    EMPTY_RETURNED = "empty_returned", "Empty returned"


CONTAINER_STATUS_ORDER: tuple[str, ...] = tuple(s.value for s in SeaImportContainerStatus)


def container_status_rank(status: str) -> int:
    try:
        return CONTAINER_STATUS_ORDER.index(status)
    except ValueError:
        return -1


class SeaImportContainer(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_containers")
    hbl = models.ForeignKey(SeaImportHBL, on_delete=models.CASCADE, related_name="containers")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="sea_import_containers")
    container_no = models.CharField(max_length=32, db_index=True)
    size_ft = models.PositiveSmallIntegerField(
        choices=((20, "20"), (40, "40")),
        default=20,
    )
    equipment_type = models.CharField(max_length=32, blank=True, help_text="e.g. GP, HC, RF")
    seal_no = models.CharField(max_length=64, blank=True)
    status = models.CharField(
        max_length=32,
        choices=SeaImportContainerStatus.choices,
        default=SeaImportContainerStatus.COLLECTED,
        db_index=True,
    )

    class Meta:
        db_table = "sea_import_containers"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "container_no"], name="uniq_sea_import_container_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "job", "status"]),
        ]

    def clean(self) -> None:
        if self.hbl_id and self.hbl.tenant_id != self.tenant_id:
            raise ValidationError({"hbl": "HBL must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.hbl_id and self.job_id and self.job_id != self.hbl.job_id:
            raise ValidationError({"job": "Must match the HBL job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportContainerStatusHistory(TimestampedModel):
    container = models.ForeignKey(
        SeaImportContainer,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=32, choices=SeaImportContainerStatus.choices)
    to_status = models.CharField(max_length=32, choices=SeaImportContainerStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_import_container_status_changes",
    )
    note = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "sea_import_container_status_history"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["container", "created_at"]),
        ]


class SeaImportDemurrageKind(models.TextChoices):
    DEMURRAGE = "demurrage", "Demurrage"
    DETENTION = "detention", "Detention"


class SeaImportDemurrageDetention(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_demurrage_records")
    kind = models.CharField(max_length=16, choices=SeaImportDemurrageKind.choices, db_index=True)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="sea_import_demurrage_records")
    container = models.ForeignKey(
        SeaImportContainer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="demurrage_records",
    )
    vendor_party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_import_demurrage_as_vendor",
    )
    free_days = models.PositiveIntegerField(default=0)
    period_start = models.DateField(db_index=True)
    period_end = models.DateField(db_index=True)
    daily_rate = models.DecimalField(max_digits=18, decimal_places=4)
    billable_days = models.PositiveIntegerField(default=0)
    calculated_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "sea_import_demurrage_detention"
        indexes = [
            models.Index(fields=["tenant", "job", "kind"]),
        ]

    def clean(self) -> None:
        if self.period_end < self.period_start:
            raise ValidationError({"period_end": "Must be on or after period start."})
        if self.daily_rate < 0:
            raise ValidationError({"daily_rate": "Cannot be negative."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.container_id:
            if self.container.tenant_id != self.tenant_id:
                raise ValidationError({"container": "Container must belong to tenant."})
            if self.container.job_id != self.job_id:
                raise ValidationError({"container": "Container must belong to the same job."})
        if self.vendor_party_id and self.vendor_party.tenant_id != self.tenant_id:
            raise ValidationError({"vendor_party": "Party must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaImportDeliveryOrderStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ISSUED = "issued", "Issued"
    CANCELLED = "cancelled", "Cancelled"


class SeaImportDeliveryOrder(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_import_delivery_orders")
    hbl = models.ForeignKey(SeaImportHBL, on_delete=models.CASCADE, related_name="delivery_orders")
    consignee = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_import_delivery_orders_as_consignee",
    )
    do_number = models.CharField(max_length=64, db_index=True)
    status = models.CharField(
        max_length=16,
        choices=SeaImportDeliveryOrderStatus.choices,
        default=SeaImportDeliveryOrderStatus.DRAFT,
        db_index=True,
    )
    issued_at = models.DateTimeField(null=True, blank=True)
    release_instructions = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_import_delivery_orders_created",
    )

    class Meta:
        db_table = "sea_import_delivery_orders"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "do_number"], name="uniq_sea_import_do_number_per_tenant"),
        ]
        ordering = ["-created_at"]

    def clean(self) -> None:
        if self.hbl_id and self.hbl.tenant_id != self.tenant_id:
            raise ValidationError({"hbl": "HBL must belong to tenant."})
        if self.consignee_id and self.consignee.tenant_id != self.tenant_id:
            raise ValidationError({"consignee": "Party must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)
