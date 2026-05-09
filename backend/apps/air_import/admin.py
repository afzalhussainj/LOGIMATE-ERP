from django.contrib import admin

from apps.air_import.models import (
    AirImportAmendment,
    AirImportDeliveryOrder,
    AirImportHAWB,
    AirImportMAWB,
    AirImportSequence,
    AirImportStatusHistory,
)


@admin.register(AirImportMAWB)
class AirImportMAWBAdmin(admin.ModelAdmin):
    list_display = ("mawb_no", "tenant", "flight_no", "arrival_date", "airline")
    list_filter = ("arrival_date",)
    search_fields = ("mawb_no", "flight_no")


@admin.register(AirImportHAWB)
class AirImportHAWBAdmin(admin.ModelAdmin):
    list_display = ("hawb_no", "mawb", "job", "status", "consignee")
    list_filter = ("status",)
    search_fields = ("hawb_no", "job__job_no")


@admin.register(AirImportDeliveryOrder)
class AirImportDeliveryOrderAdmin(admin.ModelAdmin):
    list_display = ("do_number", "hawb", "status", "issued_at")


@admin.register(AirImportAmendment)
class AirImportAmendmentAdmin(admin.ModelAdmin):
    list_display = ("amendment_no", "subject", "hawb", "mawb", "created_at")


@admin.register(AirImportStatusHistory)
class AirImportStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("hawb", "from_status", "to_status", "created_at")


@admin.register(AirImportSequence)
class AirImportSequenceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "kind", "year", "last_sequence")
