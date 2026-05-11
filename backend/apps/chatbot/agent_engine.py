"""
AgentEngine — Phase 16/17/18 message processing pipeline.

Phase 16: intent extraction, permission + field preflights, routing.
Phase 17: slot-filling continuation, conflict detection, cancellation.
Phase 18: confirmation parsing, rich confirmation messages, atomic approval flow.

Design rules:
  - One LLM call per user message (Phase 16)
  - Pending MISSING_INFO context is read from the last assistant message
    (stored in ChatbotMessage.extracted_fields + action_type)
  - Conflict detection is deterministic — no LLM involved
  - Permission is re-checked on every slot-filling continuation
  - Cancellation is keyword-based; the LLM is never asked to decide it
  - Confirmation parsing is keyword-based; HIGH/CRITICAL risk requires strong phrases
  - Execution uses CONFIRMED→EXECUTING optimistic lock to prevent double execution

The LLM is never used for:
  - Permission decisions (RBAC via AGENT_ACTION_REGISTRY)
  - Required-field decisions (schema via AGENT_ACTION_REGISTRY)
  - Conflict detection or resolution
  - Confirmation parsing
  - DB writes
"""

from __future__ import annotations

import logging

from django.utils import timezone

from apps.chatbot.actions.agent_registry import AGENT_ACTION_REGISTRY
from apps.chatbot.actions.definitions import AgentActionDefinition, RiskLevel
from apps.chatbot.ai_provider import BaseAIProvider, IntentResult, get_ai_provider
from apps.chatbot.models import (
    ActionLogStatus,
    ChatbotActionLog,
    ChatbotConversation,
    ChatbotMessage,
    MessageState,
)

logger = logging.getLogger(__name__)

# ── Cost-control constants ────────────────────────────────────────────── #
MAX_INPUT_CHARS = 4_000
MAX_HISTORY_MESSAGES = 6

# ── Cancellation detection ────────────────────────────────────────────── #
_CANCEL_KEYWORDS: frozenset[str] = frozenset({
    "cancel", "cancel this", "cancel it", "stop", "stop this",
    "never mind", "nevermind", "abort", "forget it", "no thanks",
    "quit", "exit",
})


def _is_cancellation(text: str) -> bool:
    """Return True if the message is clearly a cancellation intent."""
    lower = text.lower().strip()
    return any(kw in lower for kw in _CANCEL_KEYWORDS)


# ── Confirmation parsing ──────────────────────────────────────────────── #

_CONFIRM_PHRASES: frozenset[str] = frozenset({
    "yes", "confirm", "approve", "proceed", "yes please", "yes do it",
    "yes create it", "yes make it", "go ahead", "do it", "yes proceed",
    "confirmed", "go ahead and confirm", "that's correct", "correct",
    "sure", "yeah", "yep", "ok", "okay",
})

_REJECT_PHRASES: frozenset[str] = frozenset({
    "no", "cancel", "stop", "do not proceed", "don't proceed", "reject",
    "don't do it", "do not do it", "never mind", "nevermind", "abort",
    "cancel it", "no thanks", "nope", "nah",
})

# HIGH and CRITICAL risk require an explicit strong phrase — "ok" / "sure" are not enough
_HIGH_RISK_CONFIRM_PHRASES: frozenset[str] = frozenset({
    "yes", "confirm", "approve", "yes please", "yes do it", "yes create it",
    "yes make it", "yes proceed", "confirmed", "go ahead and confirm",
    "go ahead", "proceed",
})


def _parse_confirmation_response(text: str, risk_level: RiskLevel) -> str:
    """
    Return "confirmed", "rejected", or "unclear".
    HIGH/CRITICAL risk requires a strong explicit phrase; vague "ok" → "unclear".
    """
    lower = text.lower().strip()
    if any(phrase in lower for phrase in _REJECT_PHRASES):
        return "rejected"
    confirm_set = (
        _HIGH_RISK_CONFIRM_PHRASES
        if risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
        else _CONFIRM_PHRASES
    )
    if any(phrase in lower for phrase in confirm_set):
        return "confirmed"
    return "unclear"


def _build_rich_confirmation_message(
    action: AgentActionDefinition, payload: dict, user_email: str
) -> str:
    """Build a rich confirmation request with action details and an audit warning."""
    risk_label = {
        RiskLevel.LOW: "Low",
        RiskLevel.MEDIUM: "Medium",
        RiskLevel.HIGH: "[HIGH RISK]",
        RiskLevel.CRITICAL: "[CRITICAL RISK]",
    }.get(action.risk_level, action.risk_level.value.upper())

    lines = [
        f"**{action.display_name}**",
        f"Module: {action.module.replace('_', ' ').title()} | Risk: {risk_label}",
        "",
        "**Details:**",
    ]
    for f in action.required_fields + action.optional_fields:
        val = payload.get(f.name)
        if val:
            lines.append(f"- {f.label}: {val}")
    lines.extend([
        "",
        f"This action will be recorded against your account ({user_email}).",
        "Reply **yes** to confirm or **no** to cancel.",
    ])
    return "\n".join(lines)


# ── Slot-filling helpers ──────────────────────────────────────────────── #

# Human-friendly fallback labels (when the FieldSchema label isn't available)
_FIELD_LABELS: dict[str, str] = {
    "mawb_no": "MAWB Number",
    "hawb_no": "HAWB Number",
    "consignee": "Consignee",
    "consignee_name": "Consignee",
    "shipper": "Shipper",
    "shipper_name": "Shipper",
    "weight": "Weight",
    "pieces": "Pieces",
    "job_no": "Job Number",
    "party_name": "Party Name",
    "amount": "Amount",
    "currency": "Currency",
    "category": "Category",
    "date_from": "Date From",
    "date_to": "Date To",
    "new_status": "New Status",
    "voucher_type": "Voucher Type",
    "debit_account": "Debit Account Code",
    "credit_account": "Credit Account Code",
    "date": "Date",
}


def _get_field_label(action: AgentActionDefinition, field_name: str) -> str:
    """Return human-friendly label for a field, preferring the FieldSchema label."""
    for f in action.required_fields + action.optional_fields:
        if f.name == field_name:
            return f.label
    return _FIELD_LABELS.get(field_name, field_name.replace("_", " ").title())


def _detect_conflicts(existing: dict, new_fields: dict) -> dict[str, dict]:
    """
    Return fields where the new message provides a DIFFERENT value from what
    was already collected.

    Returns: {field_name: {"old": old_value, "new": new_value}, ...}
    """
    return {
        k: {"old": existing[k], "new": v}
        for k, v in new_fields.items()
        if k in existing
        and existing[k]
        and str(existing[k]).strip() != str(v).strip()
    }


def _build_confirmation_summary(
    action: AgentActionDefinition, payload: dict
) -> str:
    """Build a human-readable confirmation block from the merged payload."""
    lines = [f"**{action.display_name}**"]
    for f in action.required_fields + action.optional_fields:
        val = payload.get(f.name)
        if val:
            lines.append(f"- {f.label}: {val}")
    return "\n".join(lines)


# ── Action-summary for the LLM prompt ────────────────────────────────── #


def _summarize_action(action: AgentActionDefinition) -> dict:
    """Compact summary sent to the LLM — no code, no internal identifiers."""
    return {
        "action_key": action.action_key,
        "display_name": action.display_name,
        "description": action.description,
        "required_fields": [
            {
                "name": f.name,
                "label": f.label,
                "description": f.description,
                "choices": list(f.choices),
            }
            for f in action.required_fields
        ],
        "optional_fields": [
            {"name": f.name, "label": f.label}
            for f in action.optional_fields
        ],
    }


# ── Engine ────────────────────────────────────────────────────────────── #


class AgentEngine:
    """
    Stateless message processor.  Instantiate per-request with user + tenant.
    Inject a provider for testing; defaults to `get_ai_provider()` in production.
    """

    def __init__(self, user, tenant, provider: BaseAIProvider | None = None) -> None:
        self.user = user
        self.tenant = tenant
        self._provider = provider or get_ai_provider()

    # ── Public API ────────────────────────────────────────────────────── #

    def process_message(
        self, conversation: ChatbotConversation, message_text: str
    ) -> dict:
        """
        Process a user message and return a response dict.

        Always contains at minimum: `state` and `reply`.
        Sensitive actions also include `confirmation_token`.
        """
        safe_text = message_text[:MAX_INPUT_CHARS]

        # ── Phase 17: slot-filling and cancellation handling ──────────── #

        pending = self._get_pending_missing_info(conversation)

        if pending:
            # Cancellation of an in-progress slot-filling session
            if _is_cancellation(safe_text):
                return {
                    "state": MessageState.INFO,
                    "reply": (
                        "Got it, I've cancelled that. What else can I help you with?"
                    ),
                }
            # Continue slot-filling with the new user input
            return self._continue_slot_filling(conversation, safe_text, pending)

        # ── Phase 18: confirmation response handling ──────────────────── #

        pending_log = self._get_pending_confirmation_log(conversation)
        if pending_log:
            return self._handle_confirmation_response(safe_text, pending_log)

        # ── Normal Phase 16 pipeline ──────────────────────────────────── #

        # RBAC-filtered action list (cost control: only available actions)
        available = AGENT_ACTION_REGISTRY.get_available_for_user(self.user)
        action_summaries = [_summarize_action(a) for a in available]

        # Capped conversation history (cost control)
        history = self._build_history(conversation)

        # Single LLM call for intent + field extraction
        intent: IntentResult = self._provider.extract_intent(
            safe_text, action_summaries, history
        )

        if intent.input_tokens or intent.output_tokens:
            logger.info(
                "agent tokens: in=%d out=%d action_key=%s conv=%s",
                intent.input_tokens,
                intent.output_tokens,
                intent.action_key,
                conversation.id,
            )

        # No clear action or low confidence → clarification
        if intent.needs_clarification:
            reply = intent.clarification_question or intent.user_friendly_summary
            return {
                "state": MessageState.INFO,
                "reply": reply or "Could you clarify what you'd like to do?",
            }

        # Unknown action_key — deterministic guard
        action = AGENT_ACTION_REGISTRY.get(intent.action_key)
        if not action:
            logger.warning(
                "AI returned unrecognised action_key=%r — rejecting", intent.action_key
            )
            return {
                "state": MessageState.INFO,
                "reply": (
                    intent.user_friendly_summary
                    or "I couldn't map that to an available action. Please rephrase."
                ),
            }

        # Permission preflight — deterministic
        perm = AGENT_ACTION_REGISTRY.check_permissions(self.user, intent.action_key)
        if not perm["allowed"]:
            return {
                "state": MessageState.PERMISSION_DENIED,
                "reply": (
                    f"You don't have permission to {action.display_name}. "
                    "Please contact your administrator."
                ),
                "action_key": intent.action_key,
            }

        # Required-field preflight — deterministic
        fields = AGENT_ACTION_REGISTRY.check_required_fields(
            intent.action_key, intent.extracted_payload
        )
        if not fields["valid"]:
            missing = fields["missing_fields"]
            lines = "\n".join(
                f"- **{f['label']}**: {f['description']}" for f in missing
            )
            return {
                "state": MessageState.MISSING_INFO,
                "reply": f"To {action.display_name}, I still need:\n{lines}",
                "action_key": intent.action_key,
                "missing_fields": missing,
                "extracted_payload": intent.extracted_payload,
            }

        # Read-only / report → execute directly
        if not action.confirmation_required:
            return self._execute_read_action(action, intent)

        # Sensitive → create pending audit log, request confirmation
        return self._create_pending_confirmation(
            conversation, safe_text, action, intent.extracted_payload,
            intent.user_friendly_summary
        )

    # ── Phase 17: slot-filling continuation ──────────────────────────── #

    def _get_pending_missing_info(
        self, conversation: ChatbotConversation
    ) -> dict | None:
        """
        If the most recent assistant message has state=MISSING_INFO, return
        the stored slot-filling context (action_key + existing_payload).

        Returns None if there is nothing pending.
        """
        last_assistant: ChatbotMessage | None = (
            conversation.messages
            .filter(role="assistant")
            .order_by("-created_at")
            .first()
        )
        if (
            last_assistant is not None
            and last_assistant.state == MessageState.MISSING_INFO
            and last_assistant.action_type
        ):
            return {
                "action_key": last_assistant.action_type,
                "existing_payload": last_assistant.extracted_fields or {},
            }
        return None

    def _continue_slot_filling(
        self,
        conversation: ChatbotConversation,
        message_text: str,
        pending_ctx: dict,
    ) -> dict:
        """
        Merge new field values into the existing slot-filling payload,
        then re-validate, check permissions, and route to the next state.
        """
        action_key: str = pending_ctx["action_key"]
        existing_payload: dict = dict(pending_ctx["existing_payload"])

        action = AGENT_ACTION_REGISTRY.get(action_key)
        if not action:
            return {
                "state": MessageState.INFO,
                "reply": "I lost track of the action we were working on. Could you start over?",
            }

        # Extract new field values from this message (one LLM call)
        available = AGENT_ACTION_REGISTRY.get_available_for_user(self.user)
        action_summaries = [_summarize_action(a) for a in available]
        history = self._build_history(conversation)
        intent = self._provider.extract_intent(message_text, action_summaries, history)

        new_fields: dict = intent.extracted_payload

        # Conflict detection (deterministic)
        conflicts = _detect_conflicts(existing_payload, new_fields)

        # Merge — new values override existing
        merged: dict = {**existing_payload, **new_fields}

        # Build conflict note for the reply
        conflict_note = ""
        if conflicts:
            lines = [
                f"- {_get_field_label(action, k)}: \"{v['old']}\" → \"{v['new']}\""
                for k, v in conflicts.items()
            ]
            conflict_note = "Updated values:\n" + "\n".join(lines) + "\n\n"

        # Permission re-check (permissions may have changed since first message)
        perm = AGENT_ACTION_REGISTRY.check_permissions(self.user, action_key)
        if not perm["allowed"]:
            return {
                "state": MessageState.PERMISSION_DENIED,
                "reply": (
                    f"You no longer have permission to {action.display_name}. "
                    "Please contact your administrator."
                ),
                "action_key": action_key,
            }

        # Required-field re-validation with merged payload
        fields_result = AGENT_ACTION_REGISTRY.check_required_fields(action_key, merged)

        if not fields_result["valid"]:
            missing = fields_result["missing_fields"]
            field_list = "\n".join(
                f"- **{f['label']}**: {f['description']}" for f in missing
            )
            return {
                "state": MessageState.MISSING_INFO,
                "reply": f"{conflict_note}I still need:\n{field_list}",
                "action_key": action_key,
                "missing_fields": missing,
                "extracted_payload": merged,
            }

        # All fields present — route to execution or confirmation
        if not action.confirmation_required:
            filled_intent = IntentResult(
                action_key=action_key,
                confidence=1.0,
                extracted_payload=merged,
                user_friendly_summary=_build_confirmation_summary(action, merged),
            )
            return self._execute_read_action(action, filled_intent)

        return self._create_pending_confirmation(
            conversation, message_text, action, merged,
            _build_confirmation_summary(action, merged),
            prefix=conflict_note,
        )

    # ── Shared routing helpers ────────────────────────────────────────── #

    def _create_pending_confirmation(
        self,
        conversation: ChatbotConversation,
        original_request: str,
        action: AgentActionDefinition,
        payload: dict,
        summary: str,
        prefix: str = "",
    ) -> dict:
        """Create a pending ChatbotActionLog and return a CONFIRM_REQUIRED response."""
        rich_msg = _build_rich_confirmation_message(action, payload, self.user.email)
        action_log = ChatbotActionLog.objects.create(
            tenant=self.tenant,
            user=self.user,
            conversation=conversation,
            action_type=action.action_key,
            module=action.module,
            entity_type=action.entity_type,
            original_request=original_request[:500],
            resolved_payload=payload,
            confirmation_text=rich_msg,
        )
        reply = f"{prefix}{rich_msg}" if prefix else rich_msg
        return {
            "state": MessageState.CONFIRM_REQUIRED,
            "reply": reply,
            "action_key": action.action_key,
            "confirmation_token": str(action_log.confirmation_token),
            "confirmation_summary": rich_msg,
        }

    # ── Phase 18: confirmation flow ───────────────────────────────────── #

    def _get_pending_confirmation_log(
        self, conversation: ChatbotConversation
    ) -> ChatbotActionLog | None:
        """
        If the last assistant message has state=CONFIRM_REQUIRED, return the
        associated PENDING ChatbotActionLog, otherwise return None.
        """
        last_assistant: ChatbotMessage | None = (
            conversation.messages
            .filter(role="assistant")
            .order_by("-created_at")
            .first()
        )
        if not (last_assistant and last_assistant.state == MessageState.CONFIRM_REQUIRED):
            return None
        # Try via message FK (set by AgentChatView after creation)
        log = last_assistant.action_logs.filter(status=ActionLogStatus.PENDING).first()
        if log:
            return log
        # Fallback: most recent PENDING log for this conversation
        return (
            ChatbotActionLog.objects
            .filter(conversation=conversation, status=ActionLogStatus.PENDING)
            .order_by("-created_at")
            .first()
        )

    def _handle_confirmation_response(
        self,
        message_text: str,
        action_log: ChatbotActionLog,
    ) -> dict:
        """
        Parse the user's response to a pending confirmation and act accordingly.
        Returns a response dict with at least `state` and `reply`.
        """
        action = AGENT_ACTION_REGISTRY.get(action_log.action_type)
        if not action:
            return {
                "state": MessageState.INFO,
                "reply": "I lost track of the action we were working on. Please start over.",
            }

        decision = _parse_confirmation_response(message_text, action.risk_level)

        if decision == "rejected":
            ChatbotActionLog.objects.filter(
                id=action_log.id, status=ActionLogStatus.PENDING
            ).update(status=ActionLogStatus.CANCELLED, updated_at=timezone.now())
            return {
                "state": MessageState.INFO,
                "reply": "Action cancelled. What else can I help you with?",
            }

        if decision == "unclear":
            if action.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
                hint = "Please reply with a clear **yes** or **no** to proceed with this high-risk action."
            else:
                hint = "Please reply **yes** to confirm or **no** to cancel."
            return {
                "state": MessageState.CONFIRM_REQUIRED,
                "reply": hint,
                "action_key": action.action_key,
                "confirmation_token": str(action_log.confirmation_token),
            }

        # "confirmed" — approve and execute
        updated = ChatbotActionLog.objects.filter(
            id=action_log.id, status=ActionLogStatus.PENDING
        ).update(
            status=ActionLogStatus.CONFIRMED,
            approved_by=self.user,
            approved_at=timezone.now(),
            updated_at=timezone.now(),
        )
        if updated == 0:
            return {
                "state": MessageState.INFO,
                "reply": "This action has already been processed.",
            }

        action_log.refresh_from_db()
        result = self.execute_confirmed(action_log)

        if result.get("status") == "executed":
            reply = (
                result.get("result", {}).get("reply")
                or f"{action.display_name} completed successfully."
            )
            return {
                "state": MessageState.COMPLETED,
                "reply": reply,
                "action_key": action.action_key,
            }

        return {
            "state": MessageState.FAILED,
            "reply": f"Execution failed: {result.get('error', 'Unknown error')}",
            "action_key": action.action_key,
        }

    def execute_confirmed(self, action_log: ChatbotActionLog) -> dict:
        """
        Atomically transition CONFIRMED → EXECUTING and execute the action.
        Idempotent: if the log is already EXECUTING/EXECUTED/FAILED, returns
        {"status": "already_executing"} without touching the DB.

        On success: status → EXECUTED, execution_result stored, audit log written.
        On failure: status → FAILED, error_message stored.
        """
        updated = ChatbotActionLog.objects.filter(
            id=action_log.id, status=ActionLogStatus.CONFIRMED
        ).update(status=ActionLogStatus.EXECUTING, updated_at=timezone.now())

        if updated == 0:
            return {"status": "already_executing", "error": "Action is already executing or was not in CONFIRMED state"}

        try:
            exec_result = self._dispatch_execution(action_log)

            ChatbotActionLog.objects.filter(id=action_log.id).update(
                status=ActionLogStatus.EXECUTED,
                executed_at=timezone.now(),
                execution_result=exec_result,
                result_summary=str(exec_result.get("reply", ""))[:500],
                updated_at=timezone.now(),
            )

            self._write_audit_log(action_log, exec_result)
            return {"status": "executed", "result": exec_result}

        except Exception as exc:
            logger.exception(
                "execute_confirmed failed action=%s log=%s",
                action_log.action_type, action_log.id,
            )
            ChatbotActionLog.objects.filter(id=action_log.id).update(
                status=ActionLogStatus.FAILED,
                error_message=str(exc)[:1000],
                updated_at=timezone.now(),
            )
            return {"status": "failed", "error": str(exc)}

    def _dispatch_execution(self, action_log: ChatbotActionLog) -> dict:
        """
        Route execution to the appropriate handler.

        Priority:
          1. Phase 20 WRITE_EXECUTOR_REGISTRY — wired real executors
          2. Phase 13 non-sensitive handlers (untouched legacy path)
          3. Placeholder for remaining Phase 15 sensitive actions
        """
        from apps.chatbot.action_registry import ACTION_REGISTRY  # noqa: PLC0415
        from apps.chatbot.actions.write_executors import WRITE_EXECUTOR_REGISTRY  # noqa: PLC0415

        agent_action = AGENT_ACTION_REGISTRY.get(action_log.action_type)

        # Phase 20: real write executors — checked first
        executor_class = WRITE_EXECUTOR_REGISTRY.get(action_log.action_type)
        if executor_class:
            executor = executor_class(self.user, self.tenant)
            try:
                result = executor.execute(action_log.resolved_payload or {})
                data = result.get("data") or {}
                return {
                    "reply": result.get("reply", "Action completed."),
                    "data": data or None,
                    "entity_id": data.get("id") if data else None,
                }
            except Exception as exc:
                logger.warning(
                    "Write executor %s failed: %s", action_log.action_type, exc
                )
                return {"reply": f"Action failed: {exc}"}

        # Phase 13 sensitive actions not yet migrated to Phase 15
        old_spec = ACTION_REGISTRY.get(action_log.action_type)
        if old_spec and old_spec.is_sensitive:
            handler = old_spec.handler_class(self.user, self.tenant)
            return handler.execute(action_log.resolved_payload)

        # Placeholder for Phase 15 sensitive actions without a Phase 20 executor yet
        display = agent_action.display_name if agent_action else action_log.action_type
        return {
            "reply": f"{display} submitted. The operation will be processed shortly.",
            "summary": f"{display} submitted.",
        }

    def _write_audit_log(self, action_log: ChatbotActionLog, result: dict) -> None:
        """Write a TenantAuditLog entry after successful execution."""
        from apps.chatbot.actions.definitions import ActionCategory  # noqa: PLC0415
        from apps.reporting.models import TenantAuditAction, TenantAuditLog  # noqa: PLC0415

        action = AGENT_ACTION_REGISTRY.get(action_log.action_type)
        _category_map = {
            ActionCategory.CREATE.value: TenantAuditAction.CREATE,
            ActionCategory.UPDATE.value: TenantAuditAction.UPDATE,
            ActionCategory.DELETE.value: TenantAuditAction.DELETE,
            ActionCategory.POST.value: TenantAuditAction.POST,
            ActionCategory.CANCEL.value: TenantAuditAction.CANCEL,
            ActionCategory.STATUS_CHANGE.value: TenantAuditAction.STATUS_CHANGE,
        }
        audit_action = _category_map.get(
            action.category.value if action else "",
            TenantAuditAction.UPDATE,
        )

        raw_id = result.get("entity_id") or action_log.entity_id or 0
        try:
            entity_id = int(raw_id)
        except (ValueError, TypeError):
            entity_id = 0

        summary = action_log.result_summary or f"{action_log.action_type} via chatbot"

        try:
            TenantAuditLog.objects.create(
                tenant=action_log.tenant,
                user=action_log.approved_by or action_log.user,
                action=audit_action,
                module=action_log.module,
                entity_type=action_log.entity_type,
                entity_id=entity_id,
                summary=summary,
                payload_before=None,
                payload_after=action_log.resolved_payload,
            )
        except Exception:
            logger.warning(
                "audit log write failed for action_log=%s", action_log.id, exc_info=True
            )

    def _execute_read_action(
        self, action: AgentActionDefinition, intent: IntentResult
    ) -> dict:
        """
        Execute read-only / report actions directly — no confirmation needed.

        Checks Phase 19 READ_EXECUTOR_REGISTRY first, then falls back to
        Phase 13 ACTION_REGISTRY handlers, then returns the AI summary.
        """
        # Phase 19: dedicated read executors
        from apps.chatbot.actions.read_executors import READ_EXECUTOR_REGISTRY  # noqa: PLC0415

        executor_class = READ_EXECUTOR_REGISTRY.get(action.action_key)
        if executor_class:
            executor = executor_class(self.user, self.tenant)
            try:
                result = executor.execute(intent.extracted_payload)
                return {
                    "state": MessageState.COMPLETED,
                    "reply": result.get("reply") or f"{action.display_name} completed.",
                    "action_key": action.action_key,
                    "data": result.get("data"),
                }
            except Exception as exc:
                logger.warning("Read executor %s failed: %s", action.action_key, exc)
                return {
                    "state": MessageState.FAILED,
                    "reply": f"Query failed: {exc}",
                    "action_key": action.action_key,
                }

        # Phase 13: legacy action handlers (non-sensitive)
        from apps.chatbot.action_registry import ACTION_REGISTRY  # noqa: PLC0415

        old_spec = ACTION_REGISTRY.get(action.action_key)
        if old_spec and not old_spec.is_sensitive:
            handler = old_spec.handler_class(self.user, self.tenant)
            try:
                result = handler.execute(intent.extracted_payload)
                return {
                    "state": MessageState.COMPLETED,
                    "reply": result.get("reply", intent.user_friendly_summary),
                    "action_key": action.action_key,
                }
            except Exception as exc:
                logger.warning("Read action %s failed: %s", action.action_key, exc)
                return {
                    "state": MessageState.FAILED,
                    "reply": f"Query failed: {exc}",
                    "action_key": action.action_key,
                }

        return {
            "state": MessageState.COMPLETED,
            "reply": intent.user_friendly_summary or f"{action.display_name} completed.",
            "action_key": action.action_key,
        }

    def _build_history(self, conversation: ChatbotConversation) -> list[dict]:
        msgs = list(
            conversation.messages.order_by("-created_at")[:MAX_HISTORY_MESSAGES]
        )
        return [{"role": m.role, "content": m.content} for m in reversed(msgs)]
