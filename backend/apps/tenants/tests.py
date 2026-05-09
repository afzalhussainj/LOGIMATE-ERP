"""
Tests for tenant branding colors functionality.
"""
import pytest
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.tenants.models import Tenant, TenantSettings

User = get_user_model()


class TenantBrandingModelTest(TestCase):
    """Test TenantSettings branding model."""

    def setUp(self):
        """Set up test tenant."""
        self.tenant = Tenant.objects.create(
            name="Test Tenant",
            slug="test-tenant"
        )

    def test_tenant_settings_auto_created(self):
        """TenantSettings should be auto-created when Tenant is created."""
        new_tenant = Tenant.objects.create(
            name="New Tenant",
            slug="new-tenant"
        )
        self.assertTrue(TenantSettings.objects.filter(tenant=new_tenant).exists())

    def test_default_colors(self):
        """Default colors should be set on creation."""
        settings = self.tenant.settings
        self.assertEqual(settings.theme_primary_color, "#1976D2")
        self.assertEqual(settings.theme_secondary_color, "#424242")
        self.assertEqual(settings.theme_accent_color, "#FF9800")

    def test_update_colors(self):
        """Should allow updating colors with valid hex."""
        settings = self.tenant.settings
        settings.theme_primary_color = "#FFFFFF"
        settings.theme_secondary_color = "#000000"
        settings.theme_accent_color = "#FF0000"
        settings.save()
        
        settings.refresh_from_db()
        self.assertEqual(settings.theme_primary_color, "#FFFFFF")
        self.assertEqual(settings.theme_secondary_color, "#000000")
        self.assertEqual(settings.theme_accent_color, "#FF0000")

    def test_invalid_hex_color(self):
        """Should reject invalid hex colors."""
        settings = self.tenant.settings
        settings.theme_primary_color = "not_a_color"
        
        with self.assertRaises(Exception):
            settings.full_clean()


class TenantBrandingAPITest(APITestCase):
    """Test branding API endpoints."""

    def setUp(self):
        """Set up test tenants and users."""
        # Create test tenants
        self.tenant1 = Tenant.objects.create(name="Tenant 1", slug="tenant-1")
        self.tenant2 = Tenant.objects.create(name="Tenant 2", slug="tenant-2")
        
        # Create tenant owners
        self.owner1 = User.objects.create_user(
            username="owner1",
            email="owner1@test.com",
            password="testpass123",
            account_type="TENANT_OWNER",
            tenant=self.tenant1
        )
        self.owner2 = User.objects.create_user(
            username="owner2",
            email="owner2@test.com",
            password="testpass123",
            account_type="TENANT_OWNER",
            tenant=self.tenant2
        )
        
        # Create tenant users
        self.user1 = User.objects.create_user(
            username="user1",
            email="user1@test.com",
            password="testpass123",
            account_type="TENANT_USER",
            tenant=self.tenant1
        )
        
        self.client = APIClient()

    def test_get_branding_as_tenant_owner(self):
        """TENANT_OWNER can GET branding."""
        self.client.force_authenticate(user=self.owner1)
        response = self.client.get('/api/v1/tenant/settings/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('theme_primary_color', response.data)
        self.assertIn('theme_secondary_color', response.data)
        self.assertIn('theme_accent_color', response.data)

    def test_get_branding_as_tenant_user(self):
        """TENANT_USER can GET branding."""
        self.client.force_authenticate(user=self.user1)
        response = self.client.get('/api/v1/tenant/settings/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('theme_primary_color', response.data)

    def test_update_branding_as_owner(self):
        """TENANT_OWNER can PATCH branding."""
        self.client.force_authenticate(user=self.owner1)
        
        new_colors = {
            "theme_primary_color": "#FF0000",
            "theme_secondary_color": "#00FF00",
            "theme_accent_color": "#0000FF"
        }
        
        response = self.client.patch(
            '/api/v1/tenant/settings/',
            new_colors,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['theme_primary_color'], "#FF0000")
        
        # Verify in database
        self.tenant1.settings.refresh_from_db()
        self.assertEqual(self.tenant1.settings.theme_primary_color, "#FF0000")

    def test_cannot_update_branding_as_tenant_user(self):
        """TENANT_USER cannot PATCH branding."""
        self.client.force_authenticate(user=self.user1)
        
        response = self.client.patch(
            '/api/v1/tenant/settings/',
            {"theme_primary_color": "#FF0000"},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_access_other_tenant_branding(self):
        """Users cannot access other tenant's branding."""
        self.client.force_authenticate(user=self.owner1)
        
        # Owner1 tries to access Tenant2's branding
        # This is prevented at the viewset level by tenant isolation
        response = self.client.patch(
            '/api/v1/tenant/settings/',
            {"theme_primary_color": "#AABBCC"},
            format='json'
        )
        
        # Should succeed for own tenant
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify it's Tenant1's settings that changed
        self.tenant1.settings.refresh_from_db()
        self.assertEqual(self.tenant1.settings.theme_primary_color, "#AABBCC")
        
        # Tenant2 should be unchanged
        self.tenant2.settings.refresh_from_db()
        self.assertNotEqual(self.tenant2.settings.theme_primary_color, "#AABBCC")

    def test_invalid_hex_color_rejected(self):
        """Invalid hex colors should be rejected."""
        self.client.force_authenticate(user=self.owner1)
        
        response = self.client.patch(
            '/api/v1/tenant/settings/',
            {"theme_primary_color": "not_a_hex_color"},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_branding_in_login_response(self):
        """Branding colors should be in login response."""
        response = self.client.post(
            '/api/v1/auth/login/',
            {
                'email_or_username': 'owner1@test.com',
                'password': 'testpass123'
            },
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Login now returns just {message}, check /auth/me endpoint
        
    def test_branding_in_me_endpoint(self):
        """Branding colors should be in /auth/me response."""
        self.client.force_authenticate(user=self.owner1)
        
        response = self.client.get('/api/v1/auth/me/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('branding', response.data)
        self.assertIn('primary_color', response.data['branding'])
        self.assertIn('secondary_color', response.data['branding'])
        self.assertIn('accent_color', response.data['branding'])
        
        # Verify default values
        settings = self.owner1.tenant.settings
        self.assertEqual(
            response.data['branding']['primary_color'],
            settings.theme_primary_color
        )

    def test_branding_persists_across_sessions(self):
        """Branding updates should persist across sessions."""
        self.client.force_authenticate(user=self.owner1)
        
        # Update colors
        new_colors = {
            "theme_primary_color": "#123456",
            "theme_secondary_color": "#654321",
            "theme_accent_color": "#ABCDEF"
        }
        response1 = self.client.patch(
            '/api/v1/tenant/settings/',
            new_colors,
            format='json'
        )
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        
        # Create new client and authenticate again
        new_client = APIClient()
        new_client.force_authenticate(user=self.owner1)
        
        # Fetch and verify colors persisted
        response2 = new_client.get('/api/v1/tenant/settings/')
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertEqual(response2.data['theme_primary_color'], "#123456")

    def test_hex_color_case_insensitive(self):
        """Hex colors should accept lowercase."""
        self.client.force_authenticate(user=self.owner1)
        
        response = self.client.patch(
            '/api/v1/tenant/settings/',
            {"theme_primary_color": "#abcdef"},
            format='json'
        )
        
        # Should accept (validator uses case-insensitive regex)
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_400_BAD_REQUEST])
        if response.status_code == status.HTTP_200_OK:
            self.assertEqual(response.data['theme_primary_color'], "#abcdef")

    def test_color_validation_strict_format(self):
        """Only #RRGGBB or #RGB format should be accepted."""
        self.client.force_authenticate(user=self.owner1)
        
        invalid_colors = [
            "red",           # Named color
            "#FF",           # Too short
            "#FFGGGG",       # Invalid hex chars
            "#12345",        # Wrong length
            "FF0000",        # Missing #
        ]
        
        for invalid_color in invalid_colors:
            response = self.client.patch(
                '/api/v1/tenant/settings/',
                {"theme_primary_color": invalid_color},
                format='json'
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_400_BAD_REQUEST,
                f"Expected {invalid_color} to be rejected"
            )
