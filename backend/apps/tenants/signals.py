"""
Signals for the tenants app.
"""
from datetime import date
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.tenants.models import Tenant, TenantSettings


@receiver(post_save, sender=Tenant)
def create_tenant_settings(sender, instance, created, **kwargs):
    """
    Create default TenantSettings when a new Tenant is created.
    """
    if created:
        TenantSettings.objects.create(
            tenant=instance,
            fiscal_year_start=date(date.today().year, 1, 1),  # Jan 1 of current year
            fiscal_year_end=date(date.today().year, 12, 31),  # Dec 31 of current year
        )
