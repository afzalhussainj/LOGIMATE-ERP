"""
Custom exceptions for the application.
"""
from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException


class TenantIsolationViolation(APIException):
    """Raised when a cross-tenant data access is attempted."""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Access to this resource is forbidden."
    default_code = "tenant_isolation_violation"


class InvalidAccountType(APIException):
    """Raised when an operation is attempted with wrong account type."""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "This operation is not allowed for your account type."
    default_code = "invalid_account_type"


class InsufficientPermissions(APIException):
    """Raised when user lacks required permissions."""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "You do not have permission to perform this action."
    default_code = "insufficient_permissions"


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Any:
    """
    Custom exception handler that formats errors consistently.
    Never leaks sensitive information or raw exception messages.
    """
    from rest_framework.views import exception_handler

    # Call DRF's default exception handler first
    response = exception_handler(exc, context)

    if response is not None:
        payload = response.data
        if isinstance(payload, dict):
            detail_val = payload.get("detail", "An error occurred")
            if isinstance(detail_val, list) and detail_val:
                message = str(detail_val[0])
            elif isinstance(detail_val, dict):
                message = str(detail_val)
            else:
                message = str(detail_val)
            field_errors = {k: v for k, v in payload.items() if k != "detail"}
        elif isinstance(payload, list) and payload:
            message = str(payload[0])
            field_errors = {}
        else:
            message = "An error occurred"
            field_errors = {}

        error_data = {
            "error": {
                "message": message,
                "code": getattr(exc, "default_code", "error"),
            }
        }
        if field_errors:
            error_data["error"]["fields"] = field_errors

        response.data = error_data

    return response
