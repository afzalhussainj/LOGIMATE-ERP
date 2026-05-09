"""Tenant-wide audit trail (supplements AccountingAuditLog for non-GL events)."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.common.models import TimestampedModel
from apps.tenants.models import Tenant


class TenantAuditAction(models.TextChoices):
    CREATE = "create", "Create"
    UPDATE = "update", "Update"
    DELETE = "delete", "Delete"
    POST = "post", "Post"
    CANCEL = "cancel", "Cancel"
    STATUS_CHANGE = "status_change", "Status change"


class TenantAuditLog(TimestampedModel):
    """Generic audit row for modules that do not post to accounting audit log."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="tenant_audit_logs")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tenant_audit_logs",
    )
    action = models.CharField(max_length=32, choices=TenantAuditAction.choices, db_index=True)
    module = models.CharField(max_length=64, db_index=True, help_text="e.g. foundation, trucking, warehouse")
    entity_type = models.CharField(max_length=64, db_index=True)
    entity_id = models.BigIntegerField(db_index=True)
    summary = models.CharField(max_length=512, blank=True)
    payload_before = models.JSONField(null=True, blank=True)
    payload_after = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "reporting_tenant_audit_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "module", "entity_type", "entity_id"]),
            models.Index(fields=["tenant", "created_at"]),
        ]
