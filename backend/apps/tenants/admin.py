"""
Django admin configuration for tenants.
"""
from django.contrib import admin

from .models import Module, Tenant, TenantModuleEntitlement


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "slug", "contact_email"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ["key", "label", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["key", "label"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(TenantModuleEntitlement)
class TenantModuleEntitlementAdmin(admin.ModelAdmin):
    list_display = ["tenant", "module", "enabled", "created_at"]
    list_filter = ["enabled", "created_at"]
    search_fields = ["tenant__name", "module__key"]
    readonly_fields = ["created_at", "updated_at"]
