"""RBAC for accounting APIs."""

from __future__ import annotations

from rest_framework import permissions
from rest_framework.request import Request

from apps.foundation.permissions import user_has_permission_key


class AccountsPermission(permissions.BasePermission):
    read_key = "accounts.chart.read"
    write_key = "accounts.chart.write"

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


class ChartAccountsPermission(AccountsPermission):
    read_key = "accounts.chart.read"
    write_key = "accounts.chart.write"


class VoucherPermission(AccountsPermission):
    read_key = "accounts.voucher.read"
    write_key = "accounts.voucher.write"


class VoucherPostPermission(permissions.BasePermission):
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
        return user_has_permission_key(user, "accounts.voucher.post")


class ReportsPermission(permissions.BasePermission):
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
        return user_has_permission_key(user, "accounts.reports.read")


class ChequePermission(AccountsPermission):
    read_key = "accounts.cheque.read"
    write_key = "accounts.cheque.write"


class ConfigPermission(AccountsPermission):
    read_key = "accounts.config.read"
    write_key = "accounts.config.write"
