"""Base action handler interface."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class FieldSpec:
    name: str
    label: str
    hint: str
    required: bool = True


class BaseActionHandler:
    """
    All action handlers inherit from this class.

    Subclasses implement:
      - required_fields property
      - resolve_fields()   – map user strings → DB-safe values
      - build_confirmation_summary() – human-readable summary
      - execute()          – perform the write via existing serializer/model
      - success_message()  – reply after successful execution
    """

    required_field_specs: list[FieldSpec] = []

    def __init__(self, user, tenant) -> None:
        self.user = user
        self.tenant = tenant

    # ------------------------------------------------------------------ #
    # Required-field validation (deterministic, no LLM)
    # ------------------------------------------------------------------ #

    def check_required_fields(self, extracted: dict) -> list[dict]:
        """Return list of missing required-field dicts."""
        missing = []
        for spec in self.required_field_specs:
            if spec.required and not extracted.get(spec.name, ""):
                missing.append(
                    {"name": spec.name, "label": spec.label, "hint": spec.hint}
                )
        return missing

    # ------------------------------------------------------------------ #
    # Overridable hooks
    # ------------------------------------------------------------------ #

    def resolve_fields(self, extracted: dict) -> dict:
        """Resolve user-supplied names/codes to DB IDs. Raise ValueError on failure."""
        return dict(extracted)

    def build_confirmation_summary(self, resolved: dict) -> str:
        raise NotImplementedError

    def execute(self, resolved: dict) -> dict:
        raise NotImplementedError

    def success_message(self, result: dict) -> str:
        return "Action completed successfully."
