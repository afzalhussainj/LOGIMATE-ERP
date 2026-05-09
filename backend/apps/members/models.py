"""
Custom User model for multi-tenant SaaS.
Supports three account types: PLATFORM_OWNER, TENANT_OWNER, TENANT_USER.
"""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from apps.common.models import TimestampedModel


class UserManager(BaseUserManager):
    """Custom manager for User model."""

    def create_user(self, email: str, username: str | None = None, password: str | None = None, **extra_fields):
        """Create and save a regular user."""
        if not email:
            raise ValueError("Users must have an email address")
        if not username:
            raise ValueError("Users must have a username")

        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)

        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, username: str | None = None, password: str | None = None, **extra_fields):
        """Create and save a superuser (Django admin)."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("account_type", "PLATFORM_OWNER")

        return self.create_user(email, username, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, TimestampedModel):
    """
    Custom User model with multi-tenant support.

    Account types:
    - PLATFORM_OWNER: Our product team (can access platform admin)
    - TENANT_OWNER: SME admin (can manage their tenant)
    - TENANT_USER: Regular user within a tenant
    """

    ACCOUNT_TYPE_CHOICES = [
        ("PLATFORM_OWNER", "Platform Owner"),
        ("TENANT_OWNER", "Tenant Owner"),
        ("TENANT_USER", "Tenant User"),
    ]

    email = models.EmailField(unique=True, db_index=True)
    username = models.CharField(max_length=150, unique=True, db_index=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)

    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPE_CHOICES,
        default="TENANT_USER",
        db_index=True,
    )

    # Tenant relationship (nullable for PLATFORM_OWNER)
    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="users",
        null=True,
        blank=True,
    )

    # Status flags
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)  # For Django admin access

    # Additional metadata
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["account_type"]),
            models.Index(fields=["tenant", "account_type"]),
        ]

    def __str__(self) -> str:
        return self.email

    @property
    def full_name(self) -> str:
        """Return the user's full name."""
        return f"{self.first_name} {self.last_name}".strip() or self.email

    def clean(self):
        """Validate user data."""
        from django.core.exceptions import ValidationError

        # Platform owners should not have a tenant
        if self.account_type == "PLATFORM_OWNER" and self.tenant:
            raise ValidationError("Platform owners cannot be assigned to a tenant.")

        # Tenant users must have a tenant
        if self.account_type in ("TENANT_OWNER", "TENANT_USER") and not self.tenant:
            raise ValidationError("Tenant users must be assigned to a tenant.")

    def save(self, *args, **kwargs):
        """Override save to ensure data consistency."""
        # Only call full_clean if not creating password (to allow set_password)
        if self.pk or not kwargs.get('force_insert'):
            self.full_clean()
        super().save(*args, **kwargs)
