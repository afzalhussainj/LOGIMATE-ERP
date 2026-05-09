"""RBAC for operational finance APIs."""

from __future__ import annotations

from rest_framework import permissions
from rest_framework.request import Request

from apps.foundation.permissions import user_has_permission_key


class _TenantScopedPermission(permissions.BasePermission):
    read_key = ""
    write_key = ""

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


class ExpensePermission(_TenantScopedPermission):
    read_key = "opfinance.expense.read"
    write_key = "opfinance.expense.write"


class ExpensePostPermission(permissions.BasePermission):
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
        return user_has_permission_key(user, "opfinance.expense.post")


class InvoicePermission(_TenantScopedPermission):
    read_key = "opfinance.invoice.read"
    write_key = "opfinance.invoice.write"


class InvoicePostPermission(permissions.BasePermission):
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
        return user_has_permission_key(user, "opfinance.invoice.post")


class DebitNotePermission(_TenantScopedPermission):
    read_key = "opfinance.debit_note.read"
    write_key = "opfinance.debit_note.write"


class DebitNotePostPermission(permissions.BasePermission):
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
        return user_has_permission_key(user, "opfinance.debit_note.post")


class CreditNotePermission(_TenantScopedPermission):
    read_key = "opfinance.credit_note.read"
    write_key = "opfinance.credit_note.write"


class CreditNotePostPermission(permissions.BasePermission):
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
        return user_has_permission_key(user, "opfinance.credit_note.post")


class ProfitabilityPermission(permissions.BasePermission):
    """Analytics endpoint — read only."""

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
        return user_has_permission_key(user, "opfinance.profitability.read")
