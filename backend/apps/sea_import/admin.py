from django.contrib import admin

from apps.sea_import.models import (
    SeaImportBooking,
    SeaImportContainer,
    SeaImportDeliveryOrder,
    SeaImportDemurrageDetention,
    SeaImportHBL,
    SeaImportMBL,
    SeaImportPort,
    SeaImportSequence,
    SeaImportVessel,
)


@admin.register(SeaImportBooking)
class SeaImportBookingAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "booking_no", "booking_date", "customer", "workflow_stage")
    list_filter = ("workflow_stage",)


@admin.register(SeaImportMBL)
class SeaImportMBLAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "mbl_no", "booking_id", "eta")


@admin.register(SeaImportHBL)
class SeaImportHBLAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "hbl_no", "mbl_id", "job_id")


@admin.register(SeaImportContainer)
class SeaImportContainerAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "container_no", "hbl_id", "status")


@admin.register(SeaImportDemurrageDetention)
class SeaImportDemurrageAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "kind", "job_id", "billable_days", "calculated_amount")


@admin.register(SeaImportDeliveryOrder)
class SeaImportDeliveryOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "do_number", "hbl_id", "status")


@admin.register(SeaImportPort)
class SeaImportPortAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "code", "name")


@admin.register(SeaImportVessel)
class SeaImportVesselAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "name", "imo_number")


@admin.register(SeaImportSequence)
class SeaImportSequenceAdmin(admin.ModelAdmin):
    list_display = ("id", "tenant", "kind", "year", "last_sequence")
