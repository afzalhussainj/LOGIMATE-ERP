"""
Django admin configuration for RBAC models.
"""
from django.contrib import admin

from .models import Permission, Role, RolePermission, UserRole


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ["key", "module", "is_active", "created_at"]
    list_filter = ["is_active", "module", "created_at"]
    search_fields = ["key", "description"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ["name", "tenant", "is_system_role", "is_active", "created_at"]
    list_filter = ["is_system_role", "is_active", "created_at"]
    search_fields = ["name", "tenant__name"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ["role", "permission", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["role__name", "permission__key"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["user__email", "role__name"]
    readonly_fields = ["created_at", "updated_at"]
