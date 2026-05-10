"""
Action registry — single source of truth for every chatbot-triggerable operation.

Each ActionSpec declares:
  - permission_key   : RBAC key checked before anything else
  - module / entity_type : for TenantAuditLog
  - is_sensitive     : True → confirmation required before execution
  - handler_class    : BaseActionHandler subclass that resolves + executes
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.chatbot.actions.base import BaseActionHandler


@dataclass(frozen=True)
class ActionSpec:
    action_type: str
    description: str
    permission_key: str
    module: str
    entity_type: str
    is_sensitive: bool
    handler_class: type  # BaseActionHandler subclass


def _build_registry() -> dict[str, ActionSpec]:
    from apps.chatbot.actions.air_import import (
        CreateAirImportHAWBHandler,
        UpdateHAWBStatusHandler,
    )
    from apps.chatbot.actions.queries import (
        GetJobDetailsHandler,
        GetJobProfitabilityHandler,
        GetOutstandingStatementHandler,
        ListAirImportHAWBsHandler,
        ListJobsHandler,
    )

    specs = [
        # ---- Sensitive: require explicit confirmation ---- #
        ActionSpec(
            action_type="create_air_import_hawb",
            description="create a new Air Import HAWB",
            permission_key="air_import.write",
            module="air_import",
            entity_type="AirImportHAWB",
            is_sensitive=True,
            handler_class=CreateAirImportHAWBHandler,
        ),
        ActionSpec(
            action_type="update_hawb_status",
            description="update an Air Import HAWB status",
            permission_key="air_import.write",
            module="air_import",
            entity_type="AirImportHAWB",
            is_sensitive=True,
            handler_class=UpdateHAWBStatusHandler,
        ),
        # ---- Non-sensitive: execute immediately ---- #
        ActionSpec(
            action_type="get_job_profitability",
            description="view job profitability",
            permission_key="opfinance.profitability.read",
            module="opfinance",
            entity_type="Job",
            is_sensitive=False,
            handler_class=GetJobProfitabilityHandler,
        ),
        ActionSpec(
            action_type="get_job_details",
            description="view job details",
            permission_key="foundation.jobs.read",
            module="foundation",
            entity_type="Job",
            is_sensitive=False,
            handler_class=GetJobDetailsHandler,
        ),
        ActionSpec(
            action_type="list_air_import_hawbs",
            description="list Air Import HAWBs",
            permission_key="air_import.read",
            module="air_import",
            entity_type="AirImportHAWB",
            is_sensitive=False,
            handler_class=ListAirImportHAWBsHandler,
        ),
        ActionSpec(
            action_type="list_jobs",
            description="list operations jobs",
            permission_key="foundation.jobs.read",
            module="foundation",
            entity_type="Job",
            is_sensitive=False,
            handler_class=ListJobsHandler,
        ),
        ActionSpec(
            action_type="get_outstanding_statement",
            description="get outstanding invoice statement for a customer",
            permission_key="opfinance.invoice.read",
            module="opfinance",
            entity_type="Invoice",
            is_sensitive=False,
            handler_class=GetOutstandingStatementHandler,
        ),
    ]

    return {s.action_type: s for s in specs}


# Singleton registry — loaded once on first import
ACTION_REGISTRY: dict[str, ActionSpec] = _build_registry()


def build_action_list_prompt() -> str:
    """Return a formatted string describing all available actions for the LLM prompt."""
    lines = []
    for spec in ACTION_REGISTRY.values():
        handler = spec.handler_class.__new__(spec.handler_class)
        fields_desc = ", ".join(
            f"{f.name} ({'required' if f.required else 'optional'})"
            for f in handler.required_field_specs
        )
        sensitive_note = " [requires confirmation]" if spec.is_sensitive else ""
        lines.append(
            f"- {spec.action_type}: {spec.description}{sensitive_note}\n"
            f"  Fields: {fields_desc or 'none'}"
        )
    return "\n".join(lines)
