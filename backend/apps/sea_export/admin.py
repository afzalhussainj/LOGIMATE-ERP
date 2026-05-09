"""Django admin registration for Sea Export."""

from django.contrib import admin

from apps.sea_export.models import (
    SeaExportBooking,
    SeaExportContainer,
    SeaExportDocumentLog,
    SeaExportHBL,
    SeaExportLoadPlan,
    SeaExportLoadPlanLine,
    SeaExportMBL,
    SeaExportPort,
    SeaExportVessel,
)


@admin.register(SeaExportPort)
class SeaExportPortAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "country", "tenant")
    search_fields = ("code", "name")


@admin.register(SeaExportVessel)
class SeaExportVesselAdmin(admin.ModelAdmin):
    list_display = ("name", "imo_number", "tenant")
    search_fields = ("name",)


@admin.register(SeaExportBooking)
class SeaExportBookingAdmin(admin.ModelAdmin):
    list_display = ("booking_no", "booking_date", "customer", "status", "tenant")
    search_fields = ("booking_no",)


@admin.register(SeaExportMBL)
class SeaExportMBLAdmin(admin.ModelAdmin):
    list_display = ("mbl_no", "booking", "etd", "eta", "status", "tenant")
    search_fields = ("mbl_no", "voyage_no")


@admin.register(SeaExportHBL)
class SeaExportHBLAdmin(admin.ModelAdmin):
    list_display = ("hbl_no", "mbl", "shipper", "consignee", "tenant")
    search_fields = ("hbl_no",)


@admin.register(SeaExportContainer)
class SeaExportContainerAdmin(admin.ModelAdmin):
    list_display = ("container_no", "hbl", "status", "tenant")
    search_fields = ("container_no",)


@admin.register(SeaExportLoadPlan)
class SeaExportLoadPlanAdmin(admin.ModelAdmin):
    list_display = ("transaction_no", "vessel", "sailing_date", "mbl", "tenant")
    search_fields = ("transaction_no", "voyage_no")


@admin.register(SeaExportLoadPlanLine)
class SeaExportLoadPlanLineAdmin(admin.ModelAdmin):
    list_display = ("load_plan", "container", "hbl", "allocated_cbm")


@admin.register(SeaExportDocumentLog)
class SeaExportDocumentLogAdmin(admin.ModelAdmin):
    list_display = ("kind", "booking", "mbl", "hbl", "created_at")
