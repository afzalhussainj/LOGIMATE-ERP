from django.contrib import admin

from apps.trucking.models import (
    TruckingContainer,
    TruckingDeliveryConfirmation,
    TruckingDriver,
    TruckingSequence,
    TruckingTrip,
    TruckingTripStatusHistory,
    TruckingVehicle,
)


@admin.register(TruckingVehicle)
class TruckingVehicleAdmin(admin.ModelAdmin):
    list_display = ("truck_no", "vehicle_type", "is_active", "tenant")


@admin.register(TruckingDriver)
class TruckingDriverAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "is_active", "tenant")


@admin.register(TruckingContainer)
class TruckingContainerAdmin(admin.ModelAdmin):
    list_display = ("container_no", "job", "tenant")


@admin.register(TruckingTrip)
class TruckingTripAdmin(admin.ModelAdmin):
    list_display = ("trip_no", "trucking_container", "status", "driver", "vehicle", "tenant")


@admin.register(TruckingTripStatusHistory)
class TruckingTripStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("trip", "from_status", "to_status", "created_at")


@admin.register(TruckingDeliveryConfirmation)
class TruckingDeliveryConfirmationAdmin(admin.ModelAdmin):
    list_display = ("trip", "receiver_name", "created_at")


@admin.register(TruckingSequence)
class TruckingSequenceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "kind", "year", "last_sequence")
