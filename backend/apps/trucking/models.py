"""Trucking: vehicles, drivers, container-linked trips, delivery confirmation."""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel
from apps.foundation.models import Job, JobModuleType, Party
from apps.tenants.models import Tenant


class TruckingExpenseCategory(models.TextChoices):
    """Mapped to opfinance ExpenseLine.trucking_expense_category when linked to a trip."""

    FUEL = "fuel", "Fuel"
    TOLL = "toll", "Toll"
    DRIVER_CHARGES = "driver_charges", "Driver charges"
    MAINTENANCE = "maintenance", "Maintenance"
    OTHER = "other", "Other"


class TruckingTripStatus(models.TextChoices):
    ASSIGNED = "assigned", "Assigned"
    PICKED_UP = "picked_up", "Picked Up"
    IN_TRANSIT = "in_transit", "In Transit"
    DELIVERED = "delivered", "Delivered"
    COMPLETED = "completed", "Completed"


TRIP_STATUS_ORDER: tuple[str, ...] = tuple(s.value for s in TruckingTripStatus)


def trip_status_rank(status: str) -> int:
    try:
        return TRIP_STATUS_ORDER.index(status)
    except ValueError:
        return -1


class TruckingSequenceKind(models.TextChoices):
    TRIP = "trip", "Trip"


class TruckingSequence(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="trucking_sequences")
    kind = models.CharField(max_length=16, choices=TruckingSequenceKind.choices)
    year = models.PositiveIntegerField()
    last_sequence = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "trucking_sequences"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "kind", "year"],
                name="uniq_trucking_seq_tenant_kind_year",
            ),
        ]


class TruckingVehicle(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="trucking_vehicles")
    truck_no = models.CharField(max_length=64, db_index=True)
    vehicle_type = models.CharField(max_length=64, blank=True, help_text="e.g. flatbed, curtain, reefer.")
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "trucking_vehicles"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "truck_no"], name="uniq_trucking_truck_no_per_tenant"),
        ]

    def clean(self) -> None:
        if not (self.truck_no or "").strip():
            raise ValidationError({"truck_no": "Truck number is required."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class TruckingDriver(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="trucking_drivers")
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "trucking_drivers"

    def clean(self) -> None:
        if not (self.full_name or "").strip():
            raise ValidationError({"full_name": "Name is required."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class TruckingContainer(TimestampedModel):
    """
    Container linkage under a trucking job (primary integration point).
    Optional FK to sea import/export equipment rows for drill-down.
    """

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="trucking_containers")
    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="trucking_containers")
    container_no = models.CharField(max_length=32, db_index=True)
    sea_import_container = models.ForeignKey(
        "sea_import.SeaImportContainer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trucking_links",
    )
    sea_export_container = models.ForeignKey(
        "sea_export.SeaExportContainer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trucking_links",
    )
    notes = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "trucking_containers"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "job", "container_no"],
                name="uniq_trucking_container_per_job",
            ),
        ]

    def clean(self) -> None:
        if self.job_id and self.job.tenant_id != self.tenant_id:
            raise ValidationError({"job": "Job must belong to tenant."})
        if self.job_id and self.job.module_type != JobModuleType.TRUCKING:
            raise ValidationError({"job": "Job must be a trucking module job."})
        if not (self.container_no or "").strip():
            raise ValidationError({"container_no": "Container number is required."})
        if self.sea_import_container_id and self.sea_export_container_id:
            raise ValidationError("Link only one sea container integration.")
        if self.sea_import_container_id:
            si = self.sea_import_container
            if si.tenant_id != self.tenant_id:
                raise ValidationError({"sea_import_container": "Container must belong to tenant."})
            if (si.container_no or "").upper() != (self.container_no or "").upper():
                raise ValidationError({"container_no": "Must match linked sea import container number."})
        if self.sea_export_container_id:
            sx = self.sea_export_container
            if sx.tenant_id != self.tenant_id:
                raise ValidationError({"sea_export_container": "Container must belong to tenant."})
            if (sx.container_no or "").upper() != (self.container_no or "").upper():
                raise ValidationError({"container_no": "Must match linked sea export container number."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class TruckingTrip(TimestampedModel):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="trucking_trips")
    trucking_container = models.ForeignKey(
        TruckingContainer,
        on_delete=models.PROTECT,
        related_name="trips",
    )
    trip_no = models.CharField(max_length=64, db_index=True)
    customer_party = models.ForeignKey(
        Party,
        on_delete=models.PROTECT,
        related_name="trucking_trips_as_customer",
    )
    vehicle = models.ForeignKey(TruckingVehicle, on_delete=models.PROTECT, related_name="trips")
    driver = models.ForeignKey(TruckingDriver, on_delete=models.PROTECT, related_name="trips")
    pickup_location = models.CharField(max_length=512, help_text="Pickup / shipper address.")
    delivery_location = models.CharField(max_length=512, help_text="Delivery / consignee address.")
    from_location_code = models.CharField(max_length=64, blank=True, help_text="Optional yard / gate code.")
    to_location_code = models.CharField(max_length=64, blank=True)
    distance_km = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    planned_dispatch_at = models.DateTimeField(null=True, blank=True, db_index=True)
    actual_dispatch_at = models.DateTimeField(null=True, blank=True)
    planned_delivery_at = models.DateTimeField(null=True, blank=True)
    actual_delivery_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=32,
        choices=TruckingTripStatus.choices,
        default=TruckingTripStatus.ASSIGNED,
        db_index=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "trucking_trips"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "trip_no"], name="uniq_trucking_trip_no_per_tenant"),
        ]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["tenant", "trucking_container"]),
        ]

    def clean(self) -> None:
        if self.trucking_container_id:
            if self.trucking_container.tenant_id != self.tenant_id:
                raise ValidationError({"trucking_container": "Container row must belong to tenant."})
            if self.customer_party_id and self.customer_party.tenant_id != self.tenant_id:
                raise ValidationError({"customer_party": "Party must belong to tenant."})
            if self.vehicle_id and self.vehicle.tenant_id != self.tenant_id:
                raise ValidationError({"vehicle": "Vehicle must belong to tenant."})
            if self.driver_id and self.driver.tenant_id != self.tenant_id:
                raise ValidationError({"driver": "Driver must belong to tenant."})
            job = self.trucking_container.job
            if self.customer_party_id and job.primary_customer_id != self.customer_party_id:
                raise ValidationError({"customer_party": "Must match the trucking job primary customer."})

    def save(self, *args, **kwargs) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class TruckingTripStatusHistory(TimestampedModel):
    trip = models.ForeignKey(TruckingTrip, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=32, choices=TruckingTripStatus.choices)
    to_status = models.CharField(max_length=32, choices=TruckingTripStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trucking_trip_status_changes",
    )
    note = models.CharField(max_length=512, blank=True)

    class Meta:
        db_table = "trucking_trip_status_history"
        ordering = ["-created_at", "-id"]


class TruckingDeliveryConfirmation(TimestampedModel):
    trip = models.OneToOneField(
        TruckingTrip,
        on_delete=models.CASCADE,
        related_name="delivery_confirmation",
    )
    receiver_name = models.CharField(max_length=255, blank=True)
    remarks = models.TextField(blank=True)
    signature_reference = models.CharField(max_length=255, blank=True, help_text="POD file id / reference.")

    class Meta:
        db_table = "trucking_delivery_confirmations"
