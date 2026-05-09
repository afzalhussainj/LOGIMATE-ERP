from django.contrib import admin

from apps.warehouse.models import (
    WarehouseAdjustment,
    WarehouseDamageLoss,
    WarehouseInward,
    WarehouseInwardLine,
    WarehouseItem,
    WarehouseLocation,
    WarehouseMovement,
    WarehouseOutward,
    WarehouseOutwardLine,
    WarehouseSequence,
    WarehouseStockBalance,
    WarehouseTransfer,
)


@admin.register(WarehouseLocation)
class WarehouseLocationAdmin(admin.ModelAdmin):
    list_display = ("location_code", "rack", "zone", "area", "is_active", "tenant")
    list_filter = ("is_active",)
    search_fields = ("location_code", "rack", "zone", "area")


@admin.register(WarehouseItem)
class WarehouseItemAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "sequence_no", "description", "sku", "tenant")
    search_fields = ("description", "sku")


class WarehouseInwardLineInline(admin.TabularInline):
    model = WarehouseInwardLine
    extra = 0


@admin.register(WarehouseInward)
class WarehouseInwardAdmin(admin.ModelAdmin):
    list_display = ("inward_no", "job", "inward_date", "status", "tenant")
    inlines = [WarehouseInwardLineInline]


class WarehouseOutwardLineInline(admin.TabularInline):
    model = WarehouseOutwardLine
    extra = 0


@admin.register(WarehouseOutward)
class WarehouseOutwardAdmin(admin.ModelAdmin):
    list_display = ("outward_no", "job", "outward_date", "status", "tenant")
    inlines = [WarehouseOutwardLineInline]


@admin.register(WarehouseStockBalance)
class WarehouseStockBalanceAdmin(admin.ModelAdmin):
    list_display = ("warehouse_item", "location", "quantity_total", "quantity_available", "quantity_remaining", "job")


@admin.register(WarehouseTransfer)
class WarehouseTransferAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "warehouse_item", "from_location", "to_location", "quantity", "transfer_date")


@admin.register(WarehouseDamageLoss)
class WarehouseDamageLossAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "kind", "quantity", "recorded_date", "warehouse_item", "location")


@admin.register(WarehouseAdjustment)
class WarehouseAdjustmentAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "direction", "quantity", "adjustment_date", "warehouse_item")


@admin.register(WarehouseMovement)
class WarehouseMovementAdmin(admin.ModelAdmin):
    list_display = ("id", "kind", "quantity", "job", "warehouse_item", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(WarehouseSequence)
class WarehouseSequenceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "kind", "year", "last_sequence")
