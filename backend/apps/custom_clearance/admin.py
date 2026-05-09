from django.contrib import admin

from apps.custom_clearance.models import (
    ClearanceCostingLine,
    ClearanceJobSheet,
    ClearancePaymentChallan,
    ClearanceStatusHistory,
    DutyTaxOverrideLog,
    GoodsDeclaration,
    GoodsDeclarationItem,
)


@admin.register(ClearanceJobSheet)
class ClearanceJobSheetAdmin(admin.ModelAdmin):
    list_display = ["id", "tenant", "job", "job_date", "branch"]
    list_filter = ["tenant"]
    search_fields = ["job__job_no", "shipper_reference", "house_reference"]


class GoodsDeclarationItemInline(admin.TabularInline):
    model = GoodsDeclarationItem
    extra = 0


@admin.register(GoodsDeclaration)
class GoodsDeclarationAdmin(admin.ModelAdmin):
    list_display = ["id", "tenant", "gd_no", "gd_date", "status", "job_sheet"]
    list_filter = ["tenant", "status"]
    search_fields = ["gd_no", "commodity"]
    inlines = [GoodsDeclarationItemInline]


@admin.register(ClearancePaymentChallan)
class ClearancePaymentChallanAdmin(admin.ModelAdmin):
    list_display = ["id", "goods_declaration", "challan_no", "payment_date", "amount"]


@admin.register(ClearanceCostingLine)
class ClearanceCostingLineAdmin(admin.ModelAdmin):
    list_display = ["id", "job_sheet", "kind", "amount", "description"]


@admin.register(DutyTaxOverrideLog)
class DutyTaxOverrideLogAdmin(admin.ModelAdmin):
    list_display = ["id", "goods_declaration", "authorized_by", "created_at"]
    search_fields = ["reason"]


@admin.register(ClearanceStatusHistory)
class ClearanceStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ["id", "goods_declaration", "from_status", "to_status", "created_at"]
