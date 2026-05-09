"""
Pytest configuration and fixtures.
"""

import pytest
from rest_framework.test import APIClient

from apps.members.models import User
from apps.tenants.models import Module, Tenant, TenantModuleEntitlement


@pytest.fixture
def api_client():
    """Return an API client for testing."""
    return APIClient()


@pytest.fixture
def platform_owner(db):
    """Create and return a platform owner user."""
    user = User.objects.create_user(
        email="platform@test.com",
        username="platform_owner",
        password="testpass123",
        account_type="PLATFORM_OWNER",
        first_name="Platform",
        last_name="Owner",
    )
    return user


@pytest.fixture
def tenant(db):
    """Create and return a test tenant."""
    tenant = Tenant.objects.create(
        name="Test Tenant",
        slug="test-tenant",
        is_active=True,
        contact_email="contact@test-tenant.com",
    )
    return tenant


@pytest.fixture
def tenant_owner(db, tenant):
    """Create and return a tenant owner user."""
    user = User.objects.create_user(
        email="owner@test-tenant.com",
        username="tenant_owner",
        password="testpass123",
        account_type="TENANT_OWNER",
        tenant=tenant,
        first_name="Tenant",
        last_name="Owner",
    )
    return user


@pytest.fixture
def tenant_user(db, tenant):
    """Create and return a tenant user."""
    user = User.objects.create_user(
        email="user@test-tenant.com",
        username="tenant_user",
        password="testpass123",
        account_type="TENANT_USER",
        tenant=tenant,
        first_name="Tenant",
        last_name="User",
    )
    return user


@pytest.fixture
def module(db):
    """Create and return a test module."""
    module = Module.objects.create(
        key="test_module",
        label="Test Module",
        description="A test module",
        is_active=True,
    )
    return module


@pytest.fixture
def tenant_with_modules(db, tenant, module):
    """Create a tenant with enabled modules."""
    TenantModuleEntitlement.objects.create(tenant=tenant, module=module, enabled=True)
    return tenant
