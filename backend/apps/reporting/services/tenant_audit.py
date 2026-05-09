"""Helpers for generic tenant audit rows."""

from __future__ import annotations

from typing import Any

from apps.reporting.models import TenantAuditAction, TenantAuditLog


def record_tenant_audit(
    *,
    tenant_id: int,
    user,
    action: str,
    module: str,
    entity_type: str,
    entity_id: int,
    summary: str = "",
    payload_before: dict[str, Any] | None = None,
    payload_after: dict[str, Any] | None = None,
) -> TenantAuditLog:
    allowed = {a.value for a in TenantAuditAction}
    if action not in allowed:
        action = TenantAuditAction.UPDATE
    return TenantAuditLog.objects.create(
        tenant_id=tenant_id,
        user=user if getattr(user, "pk", None) else None,
        action=action,
        module=module,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary[:512],
        payload_before=payload_before,
        payload_after=payload_after,
    )
