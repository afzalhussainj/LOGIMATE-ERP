"""
Tests for authentication endpoints.
Tests cookie-based JWT authentication flow.
"""

import pytest
from django.conf import settings
from rest_framework import status


@pytest.mark.django_db
class TestLoginView:
    """Tests for login endpoint."""

    def test_login_success_platform_owner(self, api_client, platform_owner):
        """Test successful login for platform owner."""
        url = "/api/v1/auth/login"
        data = {"email_or_username": "platform@test.com", "password": "testpass123"}

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data.get("message") == "Login successful"

        # Check cookies are set
        assert settings.JWT_COOKIE_NAME in response.cookies
        assert settings.REFRESH_COOKIE_NAME in response.cookies

        # Verify cookie attributes
        access_cookie = response.cookies[settings.JWT_COOKIE_NAME]
        assert access_cookie["httponly"] is True
        assert access_cookie["path"] == settings.JWT_COOKIE_PATH

        api_client.cookies.update(response.cookies)
        me = api_client.get("/api/v1/auth/me")
        assert me.status_code == status.HTTP_200_OK
        assert me.data["user"]["email"] == "platform@test.com"
        assert me.data["user"]["account_type"] == "PLATFORM_OWNER"
        assert me.data["tenant"] is None
        assert me.data["enabled_modules"] == []

    def test_login_success_tenant_owner(self, api_client, tenant_owner, tenant_with_modules):
        """Test successful login for tenant owner."""
        url = "/api/v1/auth/login"
        data = {"email_or_username": "owner@test-tenant.com", "password": "testpass123"}

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data.get("message") == "Login successful"

        # Check cookies are set
        assert settings.JWT_COOKIE_NAME in response.cookies
        assert settings.REFRESH_COOKIE_NAME in response.cookies

        api_client.cookies.update(response.cookies)
        me = api_client.get("/api/v1/auth/me")
        assert me.status_code == status.HTTP_200_OK
        assert me.data["user"]["email"] == "owner@test-tenant.com"
        assert me.data["user"]["account_type"] == "TENANT_OWNER"
        assert me.data["tenant"] is not None
        assert me.data["tenant"]["name"] == "Test Tenant"
        assert me.data["tenant"]["slug"] == "test-tenant"
        assert len(me.data["enabled_modules"]) > 0
        assert any(m.get("key") == "test_module" for m in me.data["enabled_modules"])

    def test_login_invalid_credentials(self, api_client, platform_owner):
        """Test login with invalid credentials."""
        url = "/api/v1/auth/login"
        data = {"email_or_username": "platform@test.com", "password": "wrongpassword"}

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "error" in response.data

    def test_login_missing_fields(self, api_client):
        """Test login with missing fields."""
        url = "/api/v1/auth/login"
        data = {"email_or_username": "platform@test.com"}

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_inactive_user(self, api_client, platform_owner):
        """Test login with inactive user."""
        platform_owner.is_active = False
        platform_owner.save()

        url = "/api/v1/auth/login"
        data = {"email_or_username": "platform@test.com", "password": "testpass123"}

        response = api_client.post(url, data, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMeView:
    """Tests for /me endpoint."""

    def test_me_success(self, api_client, platform_owner):
        """Test /me endpoint with valid authentication."""
        # Login first to get cookies
        login_url = "/api/v1/auth/login"
        login_data = {"email_or_username": "platform@test.com", "password": "testpass123"}
        login_response = api_client.post(login_url, login_data, format="json")
        api_client.cookies.update(login_response.cookies)

        # Call /me endpoint
        me_url = "/api/v1/auth/me"
        response = api_client.get(me_url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["user"]["email"] == "platform@test.com"
        assert response.data["user"]["account_type"] == "PLATFORM_OWNER"

    def test_me_unauthenticated(self, api_client):
        """Test /me endpoint without authentication."""
        url = "/api/v1/auth/me"
        response = api_client.get(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestRefreshView:
    """Tests for token refresh endpoint."""

    def test_refresh_success(self, api_client, platform_owner):
        """Test successful token refresh."""
        # Login first
        login_url = "/api/v1/auth/login"
        login_data = {"email_or_username": "platform@test.com", "password": "testpass123"}
        login_response = api_client.post(login_url, login_data, format="json")
        api_client.cookies.update(login_response.cookies)

        # Call refresh endpoint
        refresh_url = "/api/v1/auth/refresh"
        response = api_client.post(refresh_url)

        assert response.status_code == status.HTTP_200_OK
        assert settings.JWT_COOKIE_NAME in response.cookies

    def test_refresh_missing_token(self, api_client):
        """Test refresh without refresh token."""
        url = "/api/v1/auth/refresh"
        response = api_client.post(url)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestLogoutView:
    """Tests for logout endpoint."""

    def test_logout_success(self, api_client, platform_owner):
        """Test successful logout."""
        # Login first
        login_url = "/api/v1/auth/login"
        login_data = {"email_or_username": "platform@test.com", "password": "testpass123"}
        login_response = api_client.post(login_url, login_data, format="json")
        api_client.cookies.update(login_response.cookies)

        # Logout
        logout_url = "/api/v1/auth/logout"
        response = api_client.post(logout_url)

        assert response.status_code == status.HTTP_200_OK
        assert "message" in response.data

        # Check cookies are cleared (max_age should be 0)
        assert settings.JWT_COOKIE_NAME in response.cookies
        assert response.cookies[settings.JWT_COOKIE_NAME].value == ""


@pytest.mark.django_db
class TestPlatformEndpoints:
    """Tests for platform admin endpoints."""

    def test_platform_tenants_requires_platform_owner(self, api_client, tenant_owner):
        """Test that platform endpoints require PLATFORM_OWNER account type."""
        # Login as tenant owner
        login_url = "/api/v1/auth/login"
        login_data = {"email_or_username": "owner@test-tenant.com", "password": "testpass123"}
        login_response = api_client.post(login_url, login_data, format="json")
        api_client.cookies.update(login_response.cookies)

        # Try to access platform endpoint
        url = "/api/v1/platform/tenants/"
        response = api_client.get(url)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_platform_tenants_success(self, api_client, platform_owner, tenant):
        """Test platform tenants endpoint with platform owner."""
        # Login as platform owner
        login_url = "/api/v1/auth/login"
        login_data = {"email_or_username": "platform@test.com", "password": "testpass123"}
        login_response = api_client.post(login_url, login_data, format="json")
        api_client.cookies.update(login_response.cookies)

        # Access platform endpoint
        url = "/api/v1/platform/tenants/"
        response = api_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data, list)
        assert len(response.data) > 0
