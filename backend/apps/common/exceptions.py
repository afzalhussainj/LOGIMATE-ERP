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
        # Standardize error response format
        error_data = {
            "error": {
                "message": response.data.get("detail", "An error occurred"),
                "code": getattr(exc, "default_code", "error"),
            }
        }

        # Include field-specific errors if present
        if isinstance(response.data, dict):
            field_errors = {
                key: value for key, value in response.data.items() if key != "detail"
            }
            if field_errors:
                error_data["error"]["fields"] = field_errors

        response.data = error_data

    return response
