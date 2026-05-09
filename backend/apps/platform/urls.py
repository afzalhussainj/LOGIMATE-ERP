"""
URL configuration for platform admin API.
"""
from django.urls import path

from .views import (
    CreateTenantOwnerView,
    ModuleListView,
    TenantDetailView,
    TenantListCreateView,
    TenantModulesView,
)

urlpatterns = [
    # Tenant management
    path("tenants/", TenantListCreateView.as_view(), name="tenant-list-create"),
    path("tenants/<int:tenant_id>/", TenantDetailView.as_view(), name="tenant-detail"),
    path("tenants/<int:tenant_id>/modules/", TenantModulesView.as_view(), name="tenant-modules"),
    # User management
    path("users/", CreateTenantOwnerView.as_view(), name="create-tenant-owner"),
    # Module management
    path("modules/", ModuleListView.as_view(), name="module-list"),
]
