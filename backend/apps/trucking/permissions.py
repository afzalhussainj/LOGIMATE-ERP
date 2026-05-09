"""RBAC for trucking APIs."""

from __future__ import annotations

from rest_framework import permissions
from rest_framework.request import Request

from apps.foundation.permissions import user_has_permission_key


class TruckingReadPermission(permissions.BasePermission):
    read_key = "trucking.read"

    def has_permission(self, request: Request, view) -> bool:
        user = request.user
        if not user.is_authenticated:
            return False
        if getattr(user, "account_type", None) == "PLATFORM_OWNER":
            return False
        if not getattr(user, "tenant_id", None):
            return False
        if user.account_type == "TENANT_OWNER":
            return True
        return user_has_permission_key(user, self.read_key)


class TruckingWritePermission(permissions.BasePermission):
    read_key = "trucking.read"
    write_key = "trucking.write"

    def has_permission(self, request: Request, view) -> bool:
        user = request.user
        if not user.is_authenticated:
            return False
        if getattr(user, "account_type", None) == "PLATFORM_OWNER":
            return False
        if not getattr(user, "tenant_id", None):
            return False
        if user.account_type == "TENANT_OWNER":
            return True
        if request.method in permissions.SAFE_METHODS:
            return user_has_permission_key(user, self.read_key)
        return user_has_permission_key(user, self.write_key)
