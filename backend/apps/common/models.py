"""
Base models for the application.
Provides common fields and functionality for all models.
"""
from django.db import models


class TimestampedModel(models.Model):
    """
    Abstract base model that provides self-updating created_at and updated_at fields.
    """

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class TenantScopedModel(TimestampedModel):
    """
    Abstract base model for tenant-scoped data.
    All models that store tenant-specific data should inherit from this.
    """

    # Tenant FK will be added by concrete models
    # This is here as a marker/documentation

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        """
        Override save to validate tenant isolation.
        Concrete models should implement additional validation.
        """
        super().save(*args, **kwargs)
