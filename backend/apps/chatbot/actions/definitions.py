"""
AgentActionDefinition — richer action descriptor for the Phase 15 registry.

Extends the Phase 13 ActionSpec concept with:
  - ActionCategory  (drives confirmation_required rule automatically)
  - RiskLevel       (drives UX prominence and future approval workflows)
  - FieldSchema     (typed field descriptors with enum support)
  - AgentActionDefinition (frozen dataclass — single source of truth per action)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ActionCategory(str, Enum):
    READ_ONLY = "read_only"
    REPORT_GENERATION = "report_generation"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    POST = "post"
    CANCEL = "cancel"
    STATUS_CHANGE = "status_change"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Categories that never require confirmation (pure reads)
_NO_CONFIRM_CATEGORIES: frozenset[ActionCategory] = frozenset(
    {ActionCategory.READ_ONLY, ActionCategory.REPORT_GENERATION}
)


@dataclass(frozen=True)
class FieldSchema:
    name: str
    label: str
    description: str
    field_type: str = "string"   # string | integer | decimal | date | uuid | choices
    required: bool = True
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class AgentActionDefinition:
    """Immutable descriptor for a single agent-triggerable operation."""

    action_key: str
    display_name: str
    description: str
    module: str
    entity_type: str
    category: ActionCategory
    risk_level: RiskLevel
    required_permissions: tuple[str, ...] = ()
    required_fields: tuple[FieldSchema, ...] = ()
    optional_fields: tuple[FieldSchema, ...] = ()

    @property
    def confirmation_required(self) -> bool:
        """Derived from category — LLM never decides this."""
        return self.category not in _NO_CONFIRM_CATEGORIES

    def to_dict(self) -> dict:
        return {
            "action_key": self.action_key,
            "display_name": self.display_name,
            "description": self.description,
            "module": self.module,
            "entity_type": self.entity_type,
            "category": self.category.value,
            "risk_level": self.risk_level.value,
            "confirmation_required": self.confirmation_required,
            "required_permissions": list(self.required_permissions),
            "required_fields": [
                {
                    "name": f.name,
                    "label": f.label,
                    "description": f.description,
                    "field_type": f.field_type,
                    "required": f.required,
                    "choices": list(f.choices),
                }
                for f in self.required_fields
            ],
            "optional_fields": [
                {
                    "name": f.name,
                    "label": f.label,
                    "description": f.description,
                    "field_type": f.field_type,
                    "required": f.required,
                    "choices": list(f.choices),
                }
                for f in self.optional_fields
            ],
        }
