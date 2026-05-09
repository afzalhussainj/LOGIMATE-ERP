"""
Tenant and Module models for multi-tenant SaaS.
Handles tenant management and module entitlements.
"""
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimestampedModel


class Tenant(TimestampedModel):
    """
    Represents an SME (tenant) in the multi-tenant system.
    Each tenant can have multiple users and module entitlements.
    """

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)

    # Additional metadata
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)

    class Meta:
        db_table = "tenants"
        indexes = [
            models.Index(fields=["slug"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self) -> str:
        return self.name


class Module(TimestampedModel):
    """
    Represents a module/feature in the platform (e.g., 'air_import', 'sea_export').
    This is a global registry that defines available modules.
    """

    key = models.CharField(max_length=100, unique=True, db_index=True)
    label = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "modules"
        indexes = [
            models.Index(fields=["key"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self) -> str:
        return self.label


class TenantModuleEntitlement(TimestampedModel):
    """
    Maps which modules are enabled for which tenants.
    Represents the module provisioning/entitlement system.
    """

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="module_entitlements",
    )
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="tenant_entitlements",
    )
    enabled = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = "tenant_module_entitlements"
        unique_together = [["tenant", "module"]]
        indexes = [
            models.Index(fields=["tenant", "enabled"]),
            models.Index(fields=["module", "enabled"]),
        ]

    def __str__(self) -> str:
        status = "enabled" if self.enabled else "disabled"
        return f"{self.tenant.name} - {self.module.label} ({status})"

    def clean(self):
        """Validate entitlement data."""
        if self.tenant and not self.tenant.is_active:
            raise ValidationError("Cannot create entitlement for inactive tenant.")

        if self.module and not self.module.is_active:
            raise ValidationError("Cannot create entitlement for inactive module.")

    def save(self, *args, **kwargs):
        """Override save to ensure validation."""
        self.full_clean()
        super().save(*args, **kwargs)


def validate_currency_code(value: str):
    """Validate that the value is a valid ISO 4217 currency code."""
    if not value or len(value) != 3 or not value.isalpha():
        raise ValidationError(
            f"'{value}' is not a valid ISO 4217 currency code. Use 3-letter format (e.g., USD, EUR)"
        )


class TenantSettings(TimestampedModel):
    """Store tenant-specific settings and preferences."""

    tenant = models.OneToOneField(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="settings",
    )
    
    # Theme settings
    theme_dark_mode = models.BooleanField(
        default=False,
        help_text="Enable dark mode for the tenant's UI",
    )
    
    # Business settings
    location = models.CharField(
        max_length=255,
        blank=True,
        help_text="Primary business location",
    )
    currency = models.CharField(
        max_length=3,
        validators=[validate_currency_code],
        default="USD",
        help_text="ISO 4217 currency code (e.g., USD, EUR, GBP)",
    )
    
    # Fiscal year
    fiscal_year_start = models.DateField(
        help_text="Start date of fiscal year",
    )
    fiscal_year_end = models.DateField(
        help_text="End date of fiscal year",
    )

    class Meta:
        db_table = "tenant_settings"
        verbose_name = "Tenant Settings"
        verbose_name_plural = "Tenant Settings"

    def __str__(self) -> str:
        return f"Settings for {self.tenant.name}"

    def clean(self):
        """Validate settings data."""
        super().clean()
        
        if self.fiscal_year_end and self.fiscal_year_start:
            if self.fiscal_year_end <= self.fiscal_year_start:
                raise ValidationError({
                    "fiscal_year_end": "Fiscal year end date must be after start date."
                })

    def save(self, *args, **kwargs):
        """Override save to ensure validation."""
        self.full_clean()
        super().save(*args, **kwargs)
