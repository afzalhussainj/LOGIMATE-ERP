"""
Views for tenant administration.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth import get_user_model
from django.db import transaction
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter

from apps.common.permissions import IsTenantOwner, TenantScopedObjectPermission
from apps.tenants.models import TenantSettings
from apps.tenants.serializers import (
    TenantSettingsSerializer,
    TenantUserListSerializer,
    TenantUserCreateSerializer,
    TenantUserUpdateSerializer,
    RoleSerializer,
    RoleCreateSerializer,
    PermissionSerializer,
    RolePermissionAssignmentSerializer,
    UserRoleAssignmentSerializer,
)
from apps.rbac.models import Role, Permission, UserRole, RolePermission

User = get_user_model()


@extend_schema_view(
    retrieve=extend_schema(
        summary="Get tenant settings",
        description="Retrieve the current tenant's settings.",
        tags=["Tenant Administration"],
    ),
    update=extend_schema(
        summary="Update tenant settings",
        description="Update the current tenant's settings.",
        tags=["Tenant Administration"],
    ),
    partial_update=extend_schema(
        summary="Partially update tenant settings",
        description="Partially update the current tenant's settings.",
        tags=["Tenant Administration"],
    ),
)
class TenantSettingsViewSet(viewsets.ViewSet):
    """
    ViewSet for managing tenant settings.
    Only allows GET and PATCH operations.
    Supports PATCH on both list endpoint (singleton) and detail endpoint.
    """
    
    serializer_class = TenantSettingsSerializer
    permission_classes = [IsAuthenticated, IsTenantOwner]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        """Get settings for the current user's tenant."""
        return TenantSettings.objects.get(tenant=self.request.user.tenant)

    def list(self, request, *args, **kwargs):
        """Get tenant settings (singleton - returns single object)."""
        instance = self.get_object()
        serializer = TenantSettingsSerializer(instance)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """Get tenant settings."""
        instance = self.get_object()
        serializer = TenantSettingsSerializer(instance)
        return Response(serializer.data)

    def update(self, request, *args, **kwargs):
        """Update tenant settings."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = TenantSettingsSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def partial_update(self, request, *args, **kwargs):
        """Partially update tenant settings."""
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)


@extend_schema_view(
    list=extend_schema(
        summary="List tenant users",
        description="List all users in the current tenant.",
        tags=["Tenant Administration"],
    ),
    create=extend_schema(
        summary="Create tenant user",
        description="Create a new TENANT_USER in the current tenant.",
        tags=["Tenant Administration"],
    ),
    retrieve=extend_schema(
        summary="Get tenant user",
        description="Retrieve details of a tenant user.",
        tags=["Tenant Administration"],
    ),
    partial_update=extend_schema(
        summary="Update tenant user",
        description="Update a tenant user's information.",
        tags=["Tenant Administration"],
    ),
    destroy=extend_schema(
        summary="Delete tenant user",
        description="Delete a tenant user (soft delete by marking inactive).",
        tags=["Tenant Administration"],
    ),
)
class TenantUserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing users within a tenant.
    Only TENANT_OWNER can access these endpoints.
    """
    
    permission_classes = [IsAuthenticated, IsTenantOwner, TenantScopedObjectPermission]
    pagination_class = PageNumberPagination
    http_method_names = ['get', 'post', 'patch', 'delete']

    def get_queryset(self):
        """Get users for the current tenant only.

        By default, both active and inactive users are returned.
        Optional query param: ?is_active=true|false
        """
        queryset = User.objects.filter(tenant=self.request.user.tenant).prefetch_related(
            'user_roles__role'
        )

        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            normalized = is_active.strip().lower()
            if normalized in ('true', '1', 'yes'):
                queryset = queryset.filter(is_active=True)
            elif normalized in ('false', '0', 'no'):
                queryset = queryset.filter(is_active=False)

        return queryset.order_by('-created_at')

    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return TenantUserCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return TenantUserUpdateSerializer
        return TenantUserListSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Create tenant user and return response in list serializer shape."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        response_serializer = TenantUserListSerializer(user)
        headers = self.get_success_headers(response_serializer.data)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def destroy(self, request, *args, **kwargs):
        """Soft delete user by marking as inactive."""
        instance = self.get_object()
        
        # Prevent deleting TENANT_OWNER
        if instance.account_type == 'TENANT_OWNER':
            return Response(
                {"error": "Cannot delete TENANT_OWNER account."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        instance.is_active = False
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(
        summary="List tenant roles",
        description="List all roles in the current tenant.",
        tags=["Tenant RBAC"],
    ),
    create=extend_schema(
        summary="Create tenant role",
        description="Create a new role in the current tenant.",
        tags=["Tenant RBAC"],
    ),
    retrieve=extend_schema(
        summary="Get tenant role",
        description="Retrieve details of a tenant role.",
        tags=["Tenant RBAC"],
    ),
    partial_update=extend_schema(
        summary="Update tenant role",
        description="Update a tenant role.",
        tags=["Tenant RBAC"],
    ),
    destroy=extend_schema(
        summary="Delete tenant role",
        description="Delete a tenant role (soft delete by marking inactive).",
        tags=["Tenant RBAC"],
    ),
)
class TenantRoleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing roles within a tenant.
    Only TENANT_OWNER can access these endpoints.
    """
    
    permission_classes = [IsAuthenticated, IsTenantOwner, TenantScopedObjectPermission]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete']

    def get_queryset(self):
        """Get roles for the current tenant only."""
        return Role.objects.filter(
            tenant=self.request.user.tenant
        ).prefetch_related('role_permissions__permission__module').order_by('name')

    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return RoleCreateSerializer
        return RoleSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Create role and return full role payload."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()

        response_serializer = RoleSerializer(role)
        headers = self.get_success_headers(response_serializer.data)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def destroy(self, request, *args, **kwargs):
        """Soft delete role by marking as inactive."""
        instance = self.get_object()
        
        # Prevent deleting system roles
        if instance.is_system_role:
            return Response(
                {"error": "Cannot delete system roles."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        instance.is_active = False
        instance.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        summary="Assign permissions to role",
        description="Assign a list of permissions to a role.",
        request=RolePermissionAssignmentSerializer,
        responses={200: RoleSerializer},
        tags=["Tenant RBAC"],
    )
    @action(detail=True, methods=['put'], url_path='permissions')
    def assign_permissions(self, request, pk=None):
        """Assign permissions to a role."""
        role = self.get_object()
        serializer = RolePermissionAssignmentSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        permission_ids = serializer.validated_data['permission_ids']
        
        with transaction.atomic():
            # Remove existing permissions
            RolePermission.objects.filter(role=role).delete()
            
            # Add new permissions
            role_permissions = [
                RolePermission(role=role, permission_id=perm_id)
                for perm_id in permission_ids
            ]
            RolePermission.objects.bulk_create(role_permissions)
        
        # Return updated role
        role.refresh_from_db()
        response_serializer = RoleSerializer(role)
        return Response(response_serializer.data)


@extend_schema_view(
    list=extend_schema(
        summary="List permissions",
        description="List all available permissions.",
        tags=["Tenant RBAC"],
    ),
)
class TenantPermissionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing permissions.
    Only TENANT_OWNER can access these endpoints.
    Read-only - permissions are created by platform admins.
    """
    
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated, IsTenantOwner]

    def get_queryset(self):
        """Get all active permissions (system + tenant-scoped)."""
        return Permission.objects.filter(
            is_active=True
        ).select_related('module').order_by('module__label', 'key')


@extend_schema(
    summary="Assign roles to user",
    description="Assign a list of roles to a tenant user.",
    request=UserRoleAssignmentSerializer,
    responses={200: TenantUserListSerializer},
    tags=["Tenant RBAC"],
)
@extend_schema_view(
    post=extend_schema(
        summary="Assign roles to user",
        description="Assign a list of roles to a tenant user.",
        tags=["Tenant RBAC"],
    ),
)
class UserRoleAssignmentViewSet(viewsets.GenericViewSet):
    """
    ViewSet for assigning roles to users.
    Only TENANT_OWNER can access these endpoints.
    """
    
    permission_classes = [IsAuthenticated, IsTenantOwner]

    def _detail_error(self, message: str, http_status: int) -> Response:
        """Return a consistent error shape for user-role endpoints."""
        return Response({"detail": message}, status=http_status)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='user_id',
                type=str,
                location=OpenApiParameter.PATH,
                description='User ID'
            ),
        ],
    )
    @action(detail=False, methods=['get', 'put'], url_path=r'(?P<user_id>[^/.]+)/roles')
    def assign_roles(self, request, user_id=None):
        """Get or assign roles for a user."""
        # Get user and ensure they belong to current tenant
        try:
            user_id_int = int(user_id)
            user = User.objects.get(
                id=user_id_int,
                tenant=request.user.tenant
            )
        except (TypeError, ValueError, User.DoesNotExist):
            return self._detail_error(
                "User not found or does not belong to your tenant.",
                status.HTTP_404_NOT_FOUND,
            )
        
        # Prevent modifying TENANT_OWNER roles
        if user.account_type == 'TENANT_OWNER':
            return self._detail_error(
                "Cannot modify roles of TENANT_OWNER account.",
                status.HTTP_400_BAD_REQUEST,
            )

        if request.method.lower() == 'get':
            assigned_roles = user.user_roles.filter(role__is_active=True).select_related('role')
            return Response(
                {
                    "user_id": user.id,
                    "role_ids": [ur.role_id for ur in assigned_roles],
                    "roles": [
                        {
                            "id": ur.role.id,
                            "name": ur.role.name,
                        }
                        for ur in assigned_roles
                    ],
                },
                status=status.HTTP_200_OK,
            )
        
        serializer = UserRoleAssignmentSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        role_ids = serializer.validated_data['role_ids']
        
        with transaction.atomic():
            # Remove existing roles
            UserRole.objects.filter(user=user).delete()
            
            # Add new roles
            user_roles = [
                UserRole(user=user, role_id=role_id)
                for role_id in role_ids
            ]
            UserRole.objects.bulk_create(user_roles)
        
        # Return updated user
        response_serializer = TenantUserListSerializer(user)
        return Response(response_serializer.data)
