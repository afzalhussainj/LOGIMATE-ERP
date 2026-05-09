"""
Platform admin API views.
Only accessible by PLATFORM_OWNER users.
"""
import logging

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsPlatformOwner
from apps.tenants.models import Module, Tenant, TenantModuleEntitlement

from .serializers import (
    ModuleSerializer,
    PlatformUserSerializer,
    TenantCreateSerializer,
    TenantModuleEntitlementSerializer,
    TenantModuleUpdateSerializer,
    TenantOwnerCreateSerializer,
    TenantSerializer,
    TenantUpdateSerializer,
)

logger = logging.getLogger(__name__)


@extend_schema_view(
    get=extend_schema(
        summary="List all tenants",
        description="Get a list of all tenants in the system (Platform Owner only)",
        responses={200: TenantSerializer(many=True)},
    ),
    post=extend_schema(
        summary="Create a new tenant",
        description="Create a new tenant (Platform Owner only)",
        request=TenantCreateSerializer,
        responses={201: TenantSerializer},
    ),
)
class TenantListCreateView(APIView):
    """
    List all tenants or create a new tenant.
    Only accessible by PLATFORM_OWNER.
    """

    permission_classes = [IsPlatformOwner]

    def get(self, request: Request) -> Response:
        """List all tenants."""
        tenants = Tenant.objects.all().order_by("-created_at")
        serializer = TenantSerializer(tenants, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @method_decorator(csrf_protect)
    def post(self, request: Request) -> Response:
        """Create a new tenant."""
        serializer = TenantCreateSerializer(data=request.data)
        if serializer.is_valid():
            tenant = serializer.save()
            logger.info(f"Tenant {tenant.name} created by {request.user.email}")
            response_serializer = TenantSerializer(tenant)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema_view(
    get=extend_schema(
        summary="Get tenant details",
        description="Get details of a specific tenant (Platform Owner only)",
        responses={200: TenantSerializer},
    ),
    patch=extend_schema(
        summary="Update tenant",
        description="Update tenant information (Platform Owner only)",
        request=TenantUpdateSerializer,
        responses={200: TenantSerializer},
    ),
)
class TenantDetailView(APIView):
    """
    Retrieve or update a specific tenant.
    Only accessible by PLATFORM_OWNER.
    """

    permission_classes = [IsPlatformOwner]

    def get_object(self, tenant_id: int) -> Tenant | None:
        """Get tenant by ID."""
        try:
            return Tenant.objects.get(id=tenant_id)
        except Tenant.DoesNotExist:
            return None

    def get(self, request: Request, tenant_id: int) -> Response:
        """Get tenant details."""
        tenant = self.get_object(tenant_id)
        if not tenant:
            return Response(
                {"error": {"message": "Tenant not found", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TenantSerializer(tenant)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @method_decorator(csrf_protect)
    def patch(self, request: Request, tenant_id: int) -> Response:
        """Update tenant."""
        tenant = self.get_object(tenant_id)
        if not tenant:
            return Response(
                {"error": {"message": "Tenant not found", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TenantUpdateSerializer(tenant, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            logger.info(f"Tenant {tenant.name} updated by {request.user.email}")
            response_serializer = TenantSerializer(tenant)
            return Response(response_serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema_view(
    get=extend_schema(
        summary="Get tenant modules",
        description="Get all module entitlements for a tenant (Platform Owner only)",
        responses={200: TenantModuleEntitlementSerializer(many=True)},
    ),
    patch=extend_schema(
        summary="Update tenant modules",
        description="Enable or disable modules for a tenant (Platform Owner only)",
        request=TenantModuleUpdateSerializer(many=True),
        responses={200: TenantModuleEntitlementSerializer(many=True)},
    ),
)
class TenantModulesView(APIView):
    """
    Manage module entitlements for a tenant.
    Only accessible by PLATFORM_OWNER.
    """

    permission_classes = [IsPlatformOwner]

    def get(self, request: Request, tenant_id: int) -> Response:
        """Get all module entitlements for a tenant."""
        try:
            tenant = Tenant.objects.get(id=tenant_id)
        except Tenant.DoesNotExist:
            return Response(
                {"error": {"message": "Tenant not found", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        entitlements = tenant.module_entitlements.all().select_related("module")
        serializer = TenantModuleEntitlementSerializer(entitlements, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @method_decorator(csrf_protect)
    def patch(self, request: Request, tenant_id: int) -> Response:
        """Update module entitlements for a tenant."""
        try:
            tenant = Tenant.objects.get(id=tenant_id)
        except Tenant.DoesNotExist:
            return Response(
                {"error": {"message": "Tenant not found", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TenantModuleUpdateSerializer(data=request.data, many=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Update or create entitlements
        for item in serializer.validated_data:
            module = Module.objects.get(id=item["module_id"])
            TenantModuleEntitlement.objects.update_or_create(
                tenant=tenant,
                module=module,
                defaults={"enabled": item["enabled"]},
            )

        logger.info(f"Modules updated for tenant {tenant.name} by {request.user.email}")

        # Return updated entitlements
        entitlements = tenant.module_entitlements.all().select_related("module")
        response_serializer = TenantModuleEntitlementSerializer(entitlements, many=True)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema_view(
    post=extend_schema(
        summary="Create tenant owner",
        description="Create a new tenant owner user (Platform Owner only)",
        request=TenantOwnerCreateSerializer,
        responses={201: PlatformUserSerializer},
    ),
)
class CreateTenantOwnerView(APIView):
    """
    Create a new tenant owner user.
    Only accessible by PLATFORM_OWNER.
    """

    permission_classes = [IsPlatformOwner]

    @method_decorator(csrf_protect)
    def post(self, request: Request) -> Response:
        """Create a new tenant owner."""
        serializer = TenantOwnerCreateSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            logger.info(f"Tenant owner {user.email} created by {request.user.email}")
            response_serializer = PlatformUserSerializer(user)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema_view(
    get=extend_schema(
        summary="List all modules",
        description="Get a list of all available modules (Platform Owner only)",
        responses={200: ModuleSerializer(many=True)},
    ),
)
class ModuleListView(APIView):
    """
    List all available modules.
    Only accessible by PLATFORM_OWNER.
    """

    permission_classes = [IsPlatformOwner]

    def get(self, request: Request) -> Response:
        """List all modules."""
        modules = Module.objects.filter(is_active=True).order_by("key")
        serializer = ModuleSerializer(modules, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
