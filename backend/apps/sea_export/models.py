"""Sea Export: booking, MBL/HBL, containers, load plans, documents."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Branch, Job, Party
from apps.tenants.models import Tenant


class IncotermCode(models.TextChoices):
    EXW = "EXW", "EXW — Ex Works"
    FCA = "FCA", "FCA — Free Carrier"
    CPT = "CPT", "CPT — Carriage Paid To"
    CIP = "CIP", "CIP — Carriage and Insurance Paid To"
    DAP = "DAP", "DAP — Delivered at Place"
    DPU = "DPU", "DPU — Delivered at Place Unloaded"
    DDP = "DDP", "DDP — Delivered Duty Paid"
    FAS = "FAS", "FAS — Free Alongside Ship"
    FOB = "FOB", "FOB — Free on Board"
    CFR = "CFR", "CFR — Cost and Freight"
    CIF = "CIF", "CIF — Cost Insurance and Freight"


class SeaExportFreightType(models.TextChoices):
    PREPAID = "prepaid", "Prepaid"
    COLLECT = "collect", "Collect"


class SeaExportServiceType(models.TextChoices):
    FCL = "fcl", "FCL"
    LCL = "lcl", "LCL"


class SeaExportSequenceKind(models.TextChoices):
    BOOKING = "booking", "Booking"
    LOAD_PLAN = "load_plan", "Load plan"


class SeaExportSequence(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_sequences")
    kind = models.CharField(max_length=32, choices=SeaExportSequenceKind.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "sea_export_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "kind", "year"],
                name="uniq_sea_export_seq_tenant_kind_year",
            ),
        ]


class SeaExportPort(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_ports")
    code = models.CharField(max_length=16, db_index=True)
    name = models.CharField(max_length=255)
    country = models.CharField(max_length=2, blank=True, help_text="ISO 3166-1 alpha-2")

    class Meta:
        db_table = "sea_export_ports"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_sea_export_port_code_per_tenant"),
        ]

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportVessel(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_vessels")
    name = models.CharField(max_length=255, db_index=True)
    imo_number = models.CharField(max_length=32, blank=True)

    class Meta:
        db_table = "sea_export_vessels"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_sea_export_vessel_name_per_tenant"),
        ]

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportBookingStatus(models.TextChoices):
    BOOKING_CREATED = "booking_created", "Booking created"
    CONTAINER_STUFFED = "container_stuffed", "Container stuffed"
    GATE_IN = "gate_in", "Gate in"
    LOADED = "loaded", "Loaded"
    SHIPPED = "shipped", "Shipped"
    COMPLETED = "completed", "Completed"


BOOKING_STATUS_FLOW = tuple(s.value for s in SeaExportBookingStatus)


class SeaExportBooking(TimestampedModel):
    """Planning header — one foundation Job per booking."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_bookings")
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_export_bookings",
    )
    booking_no = models.CharField(max_length=64, db_index=True)
    booking_date = models.DateField(db_index=True)
    customer = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_export_bookings_as_customer",
    )
    shipper = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_export_bookings_as_shipper",
    )
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="sea_export_booking",
    )
    pol = models.ForeignKey(
        SeaExportPort,
        on_delete=models.PROTECT,
        related_name="bookings_as_pol",
    )
    pod = models.ForeignKey(
        SeaExportPort,
        on_delete=models.PROTECT,
        related_name="bookings_as_pod",
    )
    final_destination = models.CharField(max_length=512, blank=True)
    freight_type = models.CharField(
        max_length=16,
        choices=SeaExportFreightType.choices,
        default=SeaExportFreightType.PREPAID,
        db_index=True,
    )
    service_type = models.CharField(
        max_length=16,
        choices=SeaExportServiceType.choices,
        default=SeaExportServiceType.FCL,
        db_index=True,
    )
    incoterms = models.CharField(
        max_length=8,
        choices=IncotermCode.choices,
        default=IncotermCode.FOB,
        db_index=True,
    )
    status = models.CharField(
        max_length=32,
        choices=SeaExportBookingStatus.choices,
        default=SeaExportBookingStatus.BOOKING_CREATED,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "sea_export_bookings"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "booking_no"], name="uniq_sea_export_booking_no_per_tenant"),
        ]

    def clean(self) -> None:
        if self.customer_id and self.customer.tenant_id != self.tenant_id:
            raise ValidationError({"customer": "Party must belong to tenant."})
        if self.shipper_id and self.shipper.tenant_id != self.tenant_id:
            raise ValidationError({"shipper": "Party must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != "sea_export":
            raise ValidationError({"job": "Job must be sea export."})
        if self.branch_id and self.branch.tenant_id != self.tenant_id:
            raise ValidationError({"branch": "Branch must belong to tenant."})
        for label, p in (("pol", self.pol), ("pod", self.pod)):
            if p and p.tenant_id != self.tenant_id:
                raise ValidationError({label: "Port must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportMBLStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    SHIPPED = "shipped", "Shipped"
    COMPLETED = "completed", "Completed"


class SeaExportMBL(TimestampedModel):
    """Ocean master BL — manual number; requires an existing booking."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_mbls")
    job = models.ForeignKey(
        Job,
        on_delete=models.PROTECT,
        related_name="sea_export_mbls",
    )
    booking = models.ForeignKey(
        SeaExportBooking,
        on_delete=models.PROTECT,
        related_name="mbls",
        help_text="Prerequisite booking record used when registering this MBL.",
    )
    mbl_no = models.CharField(max_length=64, db_index=True)
    shipping_line = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_export_mbls_as_carrier",
        null=True,
        blank=True,
    )
    vessel = models.ForeignKey(
        SeaExportVessel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_export_mbls",
    )
    voyage_no = models.CharField(max_length=64, blank=True)
    etd = models.DateField(null=True, blank=True, db_index=True)
    eta = models.DateField(null=True, blank=True, db_index=True)
    status = models.CharField(
        max_length=32,
        choices=SeaExportMBLStatus.choices,
        default=SeaExportMBLStatus.DRAFT,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "sea_export_mbls"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "mbl_no"], name="uniq_sea_export_mbl_no_per_tenant"),
        ]

    def clean(self) -> None:
        if self.job_id:
            if self.job.tenant_id != self.tenant_id:
                raise ValidationError({"job": "Job must belong to tenant."})
            if self.job.module_type != "sea_export":
                raise ValidationError({"job": "Job must be sea export."})
        if self.booking_id:
            if self.booking.tenant_id != self.tenant_id:
                raise ValidationError({"booking": "Booking must belong to tenant."})
        if self.shipping_line_id and self.shipping_line.tenant_id != self.tenant_id:
            raise ValidationError({"shipping_line": "Party must belong to tenant."})
        if self.vessel_id and self.vessel.tenant_id != self.tenant_id:
            raise ValidationError({"vessel": "Vessel must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportHBLStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    BOOKED = "booked", "Booked under MBL"
    SHIPPED = "shipped", "Shipped"
    COMPLETED = "completed", "Completed"


class SeaExportHBL(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_hbls")
    mbl = models.ForeignKey(SeaExportMBL, on_delete=models.CASCADE, related_name="hbls")
    job = models.OneToOneField(
        Job,
        on_delete=models.PROTECT,
        related_name="sea_export_hbl",
    )
    hbl_no = models.CharField(max_length=64, db_index=True)
    shipper = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_export_hbls_as_shipper",
    )
    consignee = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="sea_export_hbls_as_consignee",
    )
    notify_party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_export_hbls_as_notify",
    )
    cargo_description = models.TextField(blank=True)
    cbm = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        help_text="Manual cubic metres entry.",
    )
    packages = models.PositiveIntegerField(null=True, blank=True)
    gross_weight_kg = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    cargo_details = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=32,
        choices=SeaExportHBLStatus.choices,
        default=SeaExportHBLStatus.DRAFT,
        db_index=True,
    )

    class Meta:
        db_table = "sea_export_hbls"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "hbl_no"], name="uniq_sea_export_hbl_no_per_tenant"),
        ]

    def clean(self) -> None:
        if self.mbl_id and self.mbl.tenant_id != self.tenant_id:
            raise ValidationError({"mbl": "MBL must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        for label, p in (("shipper", self.shipper), ("consignee", self.consignee), ("notify_party", self.notify_party)):
            if p and p.tenant_id != self.tenant_id:
                raise ValidationError({label: "Party must belong to tenant."})
        if self.cbm is not None and self.cbm < 0:
            raise ValidationError({"cbm": "CBM cannot be negative."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportContainerStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    STUFFED = "stuffed", "Stuffed"
    GATE_IN = "gate_in", "Gate in"
    LOADED = "loaded", "Loaded"
    SHIPPED = "shipped", "Shipped"
    COMPLETED = "completed", "Completed"


CONTAINER_STATUS_ORDER = tuple(s.value for s in SeaExportContainerStatus)


class SeaExportContainer(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_containers")
    hbl = models.ForeignKey(SeaExportHBL, on_delete=models.CASCADE, related_name="containers")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="sea_export_containers")
    container_no = models.CharField(max_length=32, db_index=True)
    size_ft = models.PositiveSmallIntegerField(choices=((20, "20"), (40, "40")), default=40)
    equipment_type = models.CharField(max_length=32, blank=True)
    seal_no = models.CharField(max_length=64, blank=True)
    gross_weight_kg = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    net_weight_kg = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=SeaExportContainerStatus.choices,
        default=SeaExportContainerStatus.PLANNED,
        db_index=True,
    )

    class Meta:
        db_table = "sea_export_containers"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "container_no"],
                name="uniq_sea_export_container_no_per_tenant",
            ),
        ]

    def clean(self) -> None:
        if self.hbl_id and self.hbl.tenant_id != self.tenant_id:
            raise ValidationError({"hbl": "HBL must belong to tenant."})
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.hbl_id and self.job_id and self.job_id != self.hbl.job_id:
            raise ValidationError({"job": "Must match HBL job."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportLoadPlan(TimestampedModel):
    """Data-driven stowage / allocation header — extensible for future visual planning."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_load_plans")
    transaction_no = models.CharField(max_length=64, db_index=True)
    vessel = models.ForeignKey(
        SeaExportVessel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="load_plans",
    )
    voyage_no = models.CharField(max_length=64, blank=True)
    sailing_date = models.DateField(null=True, blank=True, db_index=True)
    remarks = models.TextField(blank=True)
    mbl = models.ForeignKey(
        SeaExportMBL,
        on_delete=models.CASCADE,
        related_name="load_plans",
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "sea_export_load_plans"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "transaction_no"], name="uniq_sea_export_load_plan_txn_per_tenant"),
        ]

    def clean(self) -> None:
        if self.vessel_id and self.vessel.tenant_id != self.tenant_id:
            raise ValidationError({"vessel": "Vessel must belong to tenant."})
        if self.mbl_id and self.mbl.tenant_id != self.tenant_id:
            raise ValidationError({"mbl": "MBL must belong to tenant."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportLoadPlanLine(TimestampedModel):
    load_plan = models.ForeignKey(SeaExportLoadPlan, on_delete=models.CASCADE, related_name="lines")
    container = models.ForeignKey(
        SeaExportContainer,
        on_delete=models.CASCADE,
        related_name="load_plan_lines",
    )
    seal_no = models.CharField(max_length=64, blank=True)
    booking = models.ForeignKey(
        SeaExportBooking,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="load_plan_lines",
    )
    hbl = models.ForeignKey(
        SeaExportHBL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="load_plan_lines",
    )
    allocated_cbm = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0.0000"))
    allocated_weight_kg = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0.000"))
    allocated_packages = models.PositiveIntegerField(default=0)
    remarks = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "sea_export_load_plan_lines"
        ordering = ["id"]

    def clean(self) -> None:
        if self.container_id and self.container.tenant_id != self.load_plan.tenant_id:
            raise ValidationError({"container": "Container must belong to same tenant as load plan."})
        if self.booking_id and self.booking.tenant_id != self.load_plan.tenant_id:
            raise ValidationError({"booking": "Booking must belong to same tenant."})
        if self.hbl_id and self.hbl.tenant_id != self.load_plan.tenant_id:
            raise ValidationError({"hbl": "HBL must belong to same tenant."})
        if self.allocated_cbm < 0:
            raise ValidationError({"allocated_cbm": "Cannot be negative."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class SeaExportDocumentKind(models.TextChoices):
    BOOKING_CONFIRMATION = "booking_confirmation", "Booking confirmation"
    BL_PRINT = "bl_print", "BL print"
    MANIFEST = "manifest", "Cargo manifest"
    SHIPMENT_DETAILS = "shipment_details", "Shipment details"


class SeaExportDocumentLog(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="sea_export_document_logs")
    kind = models.CharField(max_length=64, choices=SeaExportDocumentKind.choices, db_index=True)
    mbl = models.ForeignKey(
        SeaExportMBL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="document_logs",
    )
    hbl = models.ForeignKey(
        SeaExportHBL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="document_logs",
    )
    booking = models.ForeignKey(
        SeaExportBooking,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="document_logs",
    )
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sea_export_documents_generated",
    )

    class Meta:
        db_table = "sea_export_document_logs"
        ordering = ["-created_at"]
