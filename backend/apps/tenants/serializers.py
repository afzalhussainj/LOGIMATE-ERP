"""
Serializers for tenant administration.
"""
from datetime import date
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from django.contrib.auth import get_user_model

from apps.tenants.models import TenantSettings
from apps.rbac.models import Role, Permission, UserRole, RolePermission

User = get_user_model()


def _parse_iso_or_date(val):
    if isinstance(val, date):
        return val
    return date.fromisoformat(str(val))


def _fiscal_dates_from_mm_dd(start_mm_dd: str, end_mm_dd: str, anchor_year: int) -> tuple[date, date]:
    """Build fiscal start/end full dates; if end falls before start in same year, roll end to next year."""
    sm, sd = map(int, start_mm_dd.split("-"))
    em, ed = map(int, end_mm_dd.split("-"))
    start_d = date(anchor_year, sm, sd)
    end_try = date(anchor_year, em, ed)
    if end_try <= start_d:
        end_d = date(anchor_year + 1, em, ed)
    else:
        end_d = end_try
    return start_d, end_d


class TenantSettingsSerializer(serializers.ModelSerializer):
    """
    Tenant settings JSON contract:

    - **Storage (DB / PATCH with full dates):** `fiscal_year_start`, `fiscal_year_end` as ISO dates.
    - **API convenience (read-only):** `financial_year_start`, `financial_year_end` as MM-DD strings.
    - **Writes:** Prefer sending `financial_year_start` + `financial_year_end` together (MM-DD); the
      serializer maps them to `fiscal_*` fields. Same logical period — one canonical meaning, two
      field naming styles for compatibility.
    """

    tenant_id = serializers.IntegerField(source="tenant.id", read_only=True)
    tenant_name = serializers.CharField(source="tenant.name", read_only=True)
    financial_year_start = serializers.SerializerMethodField(read_only=True)
    financial_year_end = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = TenantSettings
        fields = [
            "tenant_id",
            "tenant_name",
            "theme_dark_mode",
            "location",
            "currency",
            "fiscal_year_start",
            "fiscal_year_end",
            "financial_year_start",
            "financial_year_end",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "tenant_id",
            "tenant_name",
            "financial_year_start",
            "financial_year_end",
            "created_at",
            "updated_at",
        ]

    def get_financial_year_start(self, obj: TenantSettings) -> str:
        return obj.fiscal_year_start.strftime("%m-%d") if obj.fiscal_year_start else ""

    def get_financial_year_end(self, obj: TenantSettings) -> str:
        return obj.fiscal_year_end.strftime("%m-%d") if obj.fiscal_year_end else ""

    def validate(self, attrs):
        data = getattr(self, "initial_data", {}) or {}
        anchor = date.today().year
        if self.instance and self.instance.fiscal_year_start:
            anchor = self.instance.fiscal_year_start.year

        new_start = attrs.get("fiscal_year_start")
        new_end = attrs.get("fiscal_year_end")

        if "financial_year_start" in data and data["financial_year_start"]:
            fs = data["financial_year_start"]
            fe = data.get("financial_year_end") or (
                self.instance.fiscal_year_end.strftime("%m-%d") if self.instance else None
            )
            if not fe:
                raise serializers.ValidationError(
                    {"financial_year_end": "Both financial year start and end are required."},
                )
            start_d, end_d = _fiscal_dates_from_mm_dd(fs, fe, anchor)
            attrs["fiscal_year_start"] = start_d
            attrs["fiscal_year_end"] = end_d
            new_start = start_d
            new_end = end_d

        elif "financial_year_end" in data and data["financial_year_end"]:
            fe = data["financial_year_end"]
            fs = data.get("financial_year_start") or (
                self.instance.fiscal_year_start.strftime("%m-%d") if self.instance else None
            )
            if not fs:
                raise serializers.ValidationError(
                    {"financial_year_start": "Both financial year start and end are required."},
                )
            start_d, end_d = _fiscal_dates_from_mm_dd(fs, fe, anchor)
            attrs["fiscal_year_start"] = start_d
            attrs["fiscal_year_end"] = end_d
            new_start = start_d
            new_end = end_d

        if new_start and new_end and new_end <= new_start:
            raise serializers.ValidationError(
                {"fiscal_year_end": "Fiscal year end must be after start date."},
            )

        return attrs

    def validate_fiscal_year_end(self, value):
        """Ensure fiscal year end is after start when fiscal dates passed explicitly."""
        fiscal_year_start = self.initial_data.get("fiscal_year_start")
        if fiscal_year_start:
            start_date = _parse_iso_or_date(fiscal_year_start)
            if value <= start_date:
                raise serializers.ValidationError("Fiscal year end must be after start date.")
        return value


class TenantUserListSerializer(serializers.ModelSerializer):
    """Serializer for listing tenant users."""

    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'account_type',
            'is_active',
            'roles',
        ]
        read_only_fields = ['id', 'account_type']

    def get_roles(self, obj):
        """Return assigned active roles for this user."""
        user_roles = obj.user_roles.filter(role__is_active=True).select_related('role')
        return [
            {
                'id': ur.role.id,
                'name': ur.role.name,
            }
            for ur in user_roles
        ]


class TenantUserCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating tenant users."""

    username = serializers.CharField(
        required=True,
        allow_blank=False,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="A user with this username already exists.",
            )
        ],
    )
    email = serializers.EmailField(
        required=True,
        allow_blank=False,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="A user with this email already exists.",
            )
        ],
    )
    first_name = serializers.CharField(required=True, allow_blank=False)
    last_name = serializers.CharField(required=True, allow_blank=False)
    password = serializers.CharField(write_only=True, required=True, min_length=8)
    is_active = serializers.BooleanField(required=False, default=True)
    account_type = serializers.CharField(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password',
            'first_name',
            'last_name',
            'account_type',
            'is_active',
        ]

    def create(self, validated_data):
        """Create TENANT_USER with hashed password and current tenant."""
        tenant = self.context['request'].user.tenant

        user = User.objects.create_user(
            **validated_data,
            account_type='TENANT_USER',
            tenant=tenant
        )

        return user


class TenantUserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating tenant users."""

    username = serializers.CharField(
        required=False,
        allow_blank=False,
        validators=[
            UniqueValidator(
                queryset=User.objects.all(),
                message="A user with this username already exists.",
            )
        ],
    )
    
    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'first_name',
            'last_name',
            'is_active',
        ]

    def validate(self, attrs):
        """Prevent modification of TENANT_OWNER accounts."""
        if self.instance and self.instance.account_type == 'TENANT_OWNER':
            raise serializers.ValidationError(
                "TENANT_OWNER accounts cannot be modified through this endpoint."
            )
        return attrs


class PermissionSerializer(serializers.ModelSerializer):
    """Serializer for permissions."""

    module_key = serializers.CharField(source='module.key', read_only=True)
    module_label = serializers.CharField(source='module.label', read_only=True)
    
    class Meta:
        model = Permission
        fields = [
            'id',
            'key',
            'description',
            'module',
            'module_key',
            'module_label',
            'is_active',
        ]
        read_only_fields = ['id']


class RoleSerializer(serializers.ModelSerializer):
    """Serializer for roles."""

    permissions = serializers.SerializerMethodField()
    permission_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Role
        fields = [
            'id',
            'name',
            'description',
            'tenant',
            'is_system_role',
            'is_active',
            'permissions',
            'permission_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'is_system_role', 'created_at', 'updated_at']

    def get_permission_count(self, obj):
        """Get number of permissions assigned to this role."""
        return obj.role_permissions.filter(permission__is_active=True).count()

    def get_permissions(self, obj):
        """Return permissions assigned to this role."""
        permissions = [rp.permission for rp in obj.role_permissions.select_related('permission', 'permission__module')]
        serializer = PermissionSerializer(permissions, many=True)
        return serializer.data

    def validate(self, attrs):
        """Ensure tenant matches request user's tenant."""
        request = self.context.get('request')
        if request and request.user:
            # For creates, set tenant from request user
            if not self.instance:
                attrs['tenant'] = request.user.tenant
            # For updates, ensure tenant matches
            elif self.instance.tenant_id != request.user.tenant_id:
                raise serializers.ValidationError("Cannot modify roles from another tenant.")
        return attrs


class RoleCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating roles."""
    
    class Meta:
        model = Role
        fields = [
            'name',
            'description',
            'is_active',
        ]

    def create(self, validated_data):
        """Create role with tenant from request user."""
        tenant = self.context['request'].user.tenant
        return Role.objects.create(**validated_data, tenant=tenant, is_system_role=False)


class RolePermissionAssignmentSerializer(serializers.Serializer):
    """Serializer for assigning permissions to a role."""

    permission_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=True,
        allow_empty=False,
    )

    def validate_permission_ids(self, value):
        """Ensure all permissions exist and are tenant-scoped."""
        tenant = self.context['request'].user.tenant
        
        permissions = Permission.objects.filter(
            id__in=value,
            is_active=True,
        )
        
        if permissions.count() != len(value):
            raise serializers.ValidationError("Some permissions do not exist or are inactive.")
        
        # Global permission registry has no tenant ownership on Permission model.
        # Kept for future extension if tenant-scoped permission records are introduced.
        
        return value


class UserRoleAssignmentSerializer(serializers.Serializer):
    """Serializer for assigning roles to a user."""

    role_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=True,
        allow_empty=False,
    )

    def validate_role_ids(self, value):
        """Ensure all roles exist and belong to the tenant."""
        tenant = self.context['request'].user.tenant
        
        roles = Role.objects.filter(
            id__in=value,
            tenant=tenant,
            is_active=True,
        )
        
        if roles.count() != len(value):
            raise serializers.ValidationError(
                "Some roles do not exist, are inactive, or do not belong to your tenant."
            )
        
        return value
