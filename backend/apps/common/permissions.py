"""
Custom permissions for the application.
"""
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class IsPlatformOwner(permissions.BasePermission):
    """
    Permission class that allows access only to PLATFORM_OWNER users.
    """

    message = "Only platform owners can access this resource."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        return request.user.account_type == "PLATFORM_OWNER"


class IsTenantOwner(permissions.BasePermission):
    """
    Permission class that allows access only to TENANT_OWNER users.
    """

    message = "Only tenant owners can access this resource."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        return request.user.account_type == "TENANT_OWNER"


class IsTenantUser(permissions.BasePermission):
    """
    Permission class that allows access to TENANT_OWNER and TENANT_USER.
    """

    message = "Only tenant users can access this resource."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        return request.user.account_type in ("TENANT_OWNER", "TENANT_USER")


class TenantScopedObjectPermission(permissions.BasePermission):
    """
    Permission class that ensures objects belong to the user's tenant.
    Used for object-level permissions to enforce tenant isolation.
    """

    message = "You do not have permission to access this resource from another tenant."

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        # Check if object has tenant_id attribute
        if hasattr(obj, 'tenant_id'):
            return obj.tenant_id == request.user.tenant_id
        
        # Check if object has tenant attribute
        if hasattr(obj, 'tenant'):
            return obj.tenant.id == request.user.tenant_id

        # If no tenant attribute, deny access for safety
        return False
