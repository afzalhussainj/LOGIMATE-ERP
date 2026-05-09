"""
Serializers for platform admin endpoints.
"""
from rest_framework import serializers

from apps.members.models import User
from apps.tenants.models import Module, Tenant, TenantModuleEntitlement


class TenantSerializer(serializers.ModelSerializer):
    """Serializer for Tenant model."""

    user_count = serializers.SerializerMethodField()
    enabled_modules_count = serializers.SerializerMethodField()

    class Meta:
        model = Tenant
        fields = [
            "id",
            "name",
            "slug",
            "is_active",
            "contact_email",
            "contact_phone",
            "user_count",
            "enabled_modules_count",
            "created_at",
            "updated_at",
        ]

    def get_user_count(self, obj: Tenant) -> int:
        """Return count of active users in this tenant."""
        return obj.users.filter(is_active=True).count()

    def get_enabled_modules_count(self, obj: Tenant) -> int:
        """Return count of enabled modules for this tenant."""
        return obj.module_entitlements.filter(enabled=True).count()


class TenantCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a new tenant."""

    class Meta:
        model = Tenant
        fields = ["name", "slug", "contact_email", "contact_phone"]

    def validate_slug(self, value: str) -> str:
        """Validate slug is unique and properly formatted."""
        if Tenant.objects.filter(slug=value).exists():
            raise serializers.ValidationError("A tenant with this slug already exists.")
        return value


class TenantUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating a tenant."""

    class Meta:
        model = Tenant
        fields = ["name", "is_active", "contact_email", "contact_phone"]


class ModuleSerializer(serializers.ModelSerializer):
    """Serializer for Module model."""

    class Meta:
        model = Module
        fields = ["id", "key", "label", "description", "is_active", "created_at"]


class TenantModuleEntitlementSerializer(serializers.ModelSerializer):
    """Serializer for tenant module entitlements."""

    module_key = serializers.CharField(source="module.key", read_only=True)
    module_label = serializers.CharField(source="module.label", read_only=True)

    class Meta:
        model = TenantModuleEntitlement
        fields = ["id", "module", "module_key", "module_label", "enabled", "created_at"]
        read_only_fields = ["id", "created_at"]


class TenantModuleUpdateSerializer(serializers.Serializer):
    """Serializer for updating tenant module entitlements."""

    module_id = serializers.IntegerField()
    enabled = serializers.BooleanField()

    def validate_module_id(self, value: int) -> int:
        """Validate module exists."""
        if not Module.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Module not found or inactive.")
        return value


class TenantOwnerCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a tenant owner user."""

    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    tenant_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "password", "tenant_id"]

    def validate_tenant_id(self, value: int) -> int:
        """Validate tenant exists and is active."""
        if not Tenant.objects.filter(id=value, is_active=True).exists():
            raise serializers.ValidationError("Tenant not found or inactive.")
        return value

    def validate_email(self, value: str) -> str:
        """Validate email is unique."""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def create(self, validated_data: dict) -> User:
        """Create a new tenant owner user."""
        tenant_id = validated_data.pop("tenant_id")
        tenant = Tenant.objects.get(id=tenant_id)

        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            account_type="TENANT_OWNER",
            tenant=tenant,
        )
        return user


class PlatformUserSerializer(serializers.ModelSerializer):
    """Serializer for platform user list."""

    tenant_name = serializers.CharField(source="tenant.name", read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "account_type",
            "tenant_name",
            "is_active",
            "created_at",
        ]
