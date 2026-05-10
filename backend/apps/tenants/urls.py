"""
URL configuration for tenant administration.
"""
from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.tenants.views import (
    TenantSettingsViewSet,
    TenantUserViewSet,
    TenantRoleViewSet,
    TenantPermissionViewSet,
    UserRoleAssignmentViewSet,
)

app_name = "tenants"

router = SimpleRouter()

# Tenant user management
router.register(r'users', TenantUserViewSet, basename='tenant-users')

# RBAC management
router.register(r'rbac/roles', TenantRoleViewSet, basename='tenant-roles')
router.register(r'rbac/permissions', TenantPermissionViewSet, basename='tenant-permissions')
router.register(r'rbac/users', UserRoleAssignmentViewSet, basename='tenant-user-roles')

urlpatterns = [
    # Explicit singleton-style settings routes
    path('settings/', TenantSettingsViewSet.as_view({'get': 'list', 'patch': 'partial_update'}), name='tenant-settings-list'),
    path('settings/<str:pk>/', TenantSettingsViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'}), name='tenant-settings-detail'),
    path('foundation/', include('apps.foundation.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('air-import/', include('apps.air_import.urls')),
    path('air-export/', include('apps.air_export.urls')),
    path('sea-import/', include('apps.sea_import.urls')),
    path('sea-export/', include('apps.sea_export.urls')),
    path('custom-clearance/', include('apps.custom_clearance.urls')),
    path('opfinance/', include('apps.opfinance.urls')),
    path('warehouse/', include('apps.warehouse.urls')),
    path('trucking/', include('apps.trucking.urls')),
    path('reporting/', include('apps.reporting.urls')),
    path('chatbot/', include('apps.chatbot.urls')),
    path('', include(router.urls)),
]
