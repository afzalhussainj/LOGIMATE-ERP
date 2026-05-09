"""
RBAC checks for foundation APIs (parties, currencies, jobs).

TENANT_OWNER has full access. PLATFORM_OWNER is denied (no tenant data).
"""

from __future__ import annotations

from rest_framework import permissions
from rest_framework.request import Request

from apps.rbac.models import Permission


def user_has_permission_key(user, perm_key: str) -> bool:
    """Return True if user has the given permission key via active roles."""
    if not user.is_authenticated:
        return False
    if user.account_type == "PLATFORM_OWNER":
        return False
    if user.account_type == "TENANT_OWNER":
        return True
    tenant_id = getattr(user, "tenant_id", None)
    if not tenant_id:
        return False
    return Permission.objects.filter(
        key=perm_key,
        is_active=True,
        role_permissions__role__tenant_id=tenant_id,
        role_permissions__role__is_active=True,
        role_permissions__role__user_roles__user_id=user.id,
    ).exists()


class FoundationPermission(permissions.BasePermission):
    """Require read/write foundation permission keys (owner bypass)."""

    read_key = "foundation.parties.read"
    write_key = "foundation.parties.write"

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


class PartiesPermission(FoundationPermission):
    read_key = "foundation.parties.read"
    write_key = "foundation.parties.write"


class CurrenciesPermission(FoundationPermission):
    read_key = "foundation.currencies.read"
    write_key = "foundation.currencies.write"


class JobsPermission(FoundationPermission):
    read_key = "foundation.jobs.read"
    write_key = "foundation.jobs.write"


class JobsReadPermission(permissions.BasePermission):
    """Read-only jobs (for profitability GET)."""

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
        return user_has_permission_key(user, "foundation.jobs.read")
