"""
Serializers for authentication and user management.
"""
from typing import Any

from django.contrib.auth import authenticate
from rest_framework import serializers

from apps.members.models import User
from apps.rbac.models import RolePermission


class LoginSerializer(serializers.Serializer):
    """Serializer for user login."""

    email_or_username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    remember_me = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """Validate login credentials."""
        email_or_username = attrs.get("email_or_username")
        password = attrs.get("password")

        if not email_or_username or not password:
            raise serializers.ValidationError("Both email/username and password are required.")

        # Try to authenticate with email first, then username
        user = authenticate(request=self.context.get("request"), email=email_or_username, password=password)
        if not user:
            user = authenticate(request=self.context.get("request"), username=email_or_username, password=password)

        if not user:
            raise serializers.ValidationError("Invalid email/username or password.")

        if not user.is_active:
            raise serializers.ValidationError("This account has been deactivated.")

        attrs["user"] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""

    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "account_type",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "account_type", "created_at"]


class SessionPayloadSerializer(serializers.Serializer):
    """
    Serializer for session payload returned after login/refresh.
    Contains user info, tenant info, enabled modules, and theme settings.
    """

    user = serializers.SerializerMethodField()
    tenant = serializers.SerializerMethodField()
    theme = serializers.SerializerMethodField()
    theme_dark_mode = serializers.SerializerMethodField()
    enabled_modules = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    def get_user(self, obj: User) -> dict[str, Any]:
        """Return user information."""
        return {
            "id": obj.id,
            "email": obj.email,
            "first_name": obj.first_name,
            "last_name": obj.last_name,
            "full_name": obj.full_name,
            "account_type": obj.account_type,
        }

    def get_tenant(self, obj: User) -> dict[str, Any] | None:
        """Return tenant information (only for tenant users)."""
        if obj.account_type in ("TENANT_OWNER", "TENANT_USER") and obj.tenant:
            return {
                "id": obj.tenant.id,
                "name": obj.tenant.name,
                "slug": obj.tenant.slug,
            }
        return None

    def get_theme(self, obj: User) -> dict[str, Any] | None:
        """Return tenant theme settings (only for tenant users)."""
        if obj.account_type in ("TENANT_OWNER", "TENANT_USER") and obj.tenant:
            if hasattr(obj.tenant, 'settings'):
                settings = obj.tenant.settings
                return {
                    "dark_mode": settings.theme_dark_mode,
                }
        return None

    def get_theme_dark_mode(self, obj: User) -> bool:
        """Return a top-level dark mode flag for frontend session bootstrap."""
        if obj.account_type in ("TENANT_OWNER", "TENANT_USER") and obj.tenant:
            if hasattr(obj.tenant, "settings"):
                return bool(obj.tenant.settings.theme_dark_mode)
        return False

    def get_enabled_modules(self, obj: User) -> list[dict[str, Any]]:
        """Return list of enabled modules with full details for the user's tenant."""
        if obj.account_type in ("TENANT_OWNER", "TENANT_USER") and obj.tenant:
            # Get enabled modules for this tenant
            entitlements = obj.tenant.module_entitlements.filter(enabled=True).select_related(
                "module"
            )
            return [
                {
                    "id": ent.module.id,
                    "key": ent.module.key,
                    "label": ent.module.label,
                    "description": ent.module.description,
                }
                for ent in entitlements
            ]
        return []

    def get_roles(self, obj: User) -> list[str]:
        """Return list of role names assigned to the user."""
        if obj.account_type in ("TENANT_OWNER", "TENANT_USER"):
            user_roles = obj.user_roles.filter(role__is_active=True).select_related("role")
            return [ur.role.name for ur in user_roles]
        return []

    def get_permissions(self, obj: User) -> list[str]:
        """Return list of permission keys assigned to the user through their roles."""
        if obj.account_type in ("TENANT_OWNER", "TENANT_USER"):
            user_roles = obj.user_roles.filter(role__is_active=True).values_list(
                "role_id", flat=True
            )
            permissions = (
                RolePermission.objects.filter(role_id__in=user_roles, permission__is_active=True)
                .select_related("permission")
                .values_list("permission__key", flat=True)
                .distinct()
            )
            return list(permissions)
        return []


class LoginSuccessSerializer(serializers.Serializer):
    """Lightweight response for login endpoint."""

    message = serializers.CharField()
