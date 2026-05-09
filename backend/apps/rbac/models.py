"""
Role-Based Access Control (RBAC) models.
Provides foundation for tenant-scoped roles and global permissions.
"""
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel


class Permission(TimestampedModel):
    """
    Global permission registry.
    Defines all possible permissions in the system (e.g., 'air_import.transactions.read').
    """

    key = models.CharField(max_length=255, unique=True, db_index=True)
    description = models.TextField(blank=True)
    module = models.ForeignKey(
        "tenants.Module",
        on_delete=models.CASCADE,
        related_name="permissions",
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "permissions"
        indexes = [
            models.Index(fields=["key"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self) -> str:
        return self.key


class Role(TimestampedModel):
    """
    Tenant-scoped role.
    Each tenant can define their own roles (e.g., 'Manager', 'Viewer').
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="roles",
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_system_role = models.BooleanField(
        default=False,
        help_text="System roles are created automatically and cannot be deleted",
    )
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "roles"
        unique_together = [["tenant", "name"]]
        indexes = [
            models.Index(fields=["tenant", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.tenant.name} - {self.name}"

    def clean(self):
        """Validate role data."""
        if self.tenant and not self.tenant.is_active:
            raise ValidationError("Cannot create role for inactive tenant.")

    def save(self, *args, **kwargs):
        """Override save to ensure validation."""
        self.full_clean()
        super().save(*args, **kwargs)


class RolePermission(TimestampedModel):
    """
    Maps permissions to roles.
    Defines what permissions are granted to each role.
    """

    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )
    permission = models.ForeignKey(
        Permission,
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )

    class Meta:
        db_table = "role_permissions"
        unique_together = [["role", "permission"]]
        indexes = [
            models.Index(fields=["role"]),
            models.Index(fields=["permission"]),
        ]

    def __str__(self) -> str:
        return f"{self.role.name} - {self.permission.key}"

    def clean(self):
        """Validate role-permission mapping."""
        if not self.role.is_active:
            raise ValidationError("Cannot assign permission to inactive role.")

        if not self.permission.is_active:
            raise ValidationError("Cannot assign inactive permission to role.")

    def save(self, *args, **kwargs):
        """Override save to ensure validation."""
        self.full_clean()
        super().save(*args, **kwargs)


class UserRole(TimestampedModel):
    """
    Maps users to roles within their tenant.
    A user can have multiple roles.
    """

    user = models.ForeignKey(
        "members.User",
        on_delete=models.CASCADE,
        related_name="user_roles",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="user_roles",
    )

    class Meta:
        db_table = "user_roles"
        unique_together = [["user", "role"]]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["role"]),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} - {self.role.name}"

    def clean(self):
        """Validate user-role assignment."""
        # Ensure user and role belong to the same tenant
        if self.user.tenant_id != self.role.tenant_id:
            raise ValidationError("User and role must belong to the same tenant.")

        if not self.user.is_active:
            raise ValidationError("Cannot assign role to inactive user.")

        if not self.role.is_active:
            raise ValidationError("Cannot assign inactive role to user.")

    def save(self, *args, **kwargs):
        """Override save to ensure validation."""
        self.full_clean()
        super().save(*args, **kwargs)
