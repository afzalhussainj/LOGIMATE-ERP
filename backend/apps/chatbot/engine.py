"""
ChatbotEngine — orchestrates every user message through intent → permission →
validation → confirmation → execution.

Design principles:
  - LLM is called exactly once per user message.
  - All permission/validation logic is deterministic (no LLM).
  - LLM never writes to the DB — only the engine does, via existing serializers.
  - Sensitive actions require a separate /confirm call before execution.
"""

from __future__ import annotations

import logging

from django.utils import timezone

from apps.chatbot.action_registry import ACTION_REGISTRY, build_action_list_prompt
from apps.chatbot.ai_client import get_ai_client
from apps.chatbot.models import (
    ActionLogStatus,
    ChatbotActionLog,
    ChatbotConversation,
    ChatbotMessage,
    MessageState,
)
from apps.foundation.permissions import user_has_permission_key
from apps.reporting.models import TenantAuditAction, TenantAuditLog

logger = logging.getLogger(__name__)

_AUDIT_ACTION_MAP = {
    "create": TenantAuditAction.CREATE,
    "update": TenantAuditAction.UPDATE,
    "delete": TenantAuditAction.DELETE,
}


def _derive_audit_action(action_type: str) -> str:
    for prefix, audit_action in _AUDIT_ACTION_MAP.items():
        if action_type.startswith(prefix):
            return audit_action
    return TenantAuditAction.UPDATE


class ChatbotEngine:
    def __init__(self, user, tenant) -> None:
        self.user = user
        self.tenant = tenant
        self._ai = get_ai_client()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def process(self, conversation: ChatbotConversation, message_text: str) -> dict:
        """Process a new user message and return a response dict."""
        history = self._build_history(conversation)
        action_list = build_action_list_prompt()

        intent = self._ai.extract_intent(message_text, history, action_list)

        # Merge with pending missing-info context if applicable
        pending = self._get_pending_context(conversation)
        if pending and intent.get("is_action"):
            intent["extracted_fields"] = {
                **pending["extracted_fields"],
                **intent.get("extracted_fields", {}),
            }
            if not intent.get("action_type"):
                intent["action_type"] = pending["action_type"]

        if not intent.get("is_action"):
            return {
                "state": MessageState.INFO,
                "reply": intent.get("natural_reply", self._help_text()),
            }

        action_type = intent.get("action_type")
        spec = ACTION_REGISTRY.get(action_type)
        if not spec:
            return {
                "state": MessageState.INFO,
                "reply": (
                    intent.get("natural_reply")
                    or "I'm not sure how to do that. Try asking me to create a HAWB, "
                    "check job profitability, or list shipments."
                ),
            }

        # Permission check (deterministic)
        if not user_has_permission_key(self.user, spec.permission_key):
            return {
                "state": MessageState.PERMISSION_DENIED,
                "reply": (
                    f"You don't have permission to {spec.description}. "
                    "Contact your administrator if you need access."
                ),
                "action_type": action_type,
            }

        extracted = intent.get("extracted_fields", {})
        handler = spec.handler_class(self.user, self.tenant)

        # Non-sensitive: execute immediately
        if not spec.is_sensitive:
            try:
                result = handler.execute(extracted)
                return {
                    "state": MessageState.COMPLETED,
                    "reply": result.get("reply", "Done."),
                    "action_type": action_type,
                }
            except Exception as exc:
                logger.warning("Read action %s failed: %s", action_type, exc)
                return {
                    "state": MessageState.FAILED,
                    "reply": f"Query failed: {exc}",
                    "action_type": action_type,
                }

        # Check required fields
        missing = handler.check_required_fields(extracted)
        if missing:
            field_list = "\n".join(
                f"- **{f['label']}**: {f['hint']}" for f in missing
            )
            reply = (
                f"To {spec.description}, I still need the following information:\n"
                f"{field_list}"
            )
            return {
                "state": MessageState.MISSING_INFO,
                "reply": reply,
                "missing_fields": missing,
                "action_type": action_type,
                "extracted_fields": extracted,
            }

        # Resolve fields and build confirmation
        try:
            resolved = handler.resolve_fields(extracted)
            summary = handler.build_confirmation_summary(resolved)
        except (ValueError, Exception) as exc:
            return {
                "state": MessageState.FAILED,
                "reply": f"Could not prepare the action: {exc}",
                "action_type": action_type,
            }

        # Create action log (pending confirmation)
        action_log = ChatbotActionLog.objects.create(
            tenant=self.tenant,
            user=self.user,
            conversation=conversation,
            action_type=action_type,
            module=spec.module,
            entity_type=spec.entity_type,
            original_request=message_text,
            resolved_payload=resolved,
            confirmation_text=summary,
        )

        return {
            "state": MessageState.CONFIRM_REQUIRED,
            "reply": f"{summary}\n\nPlease confirm or cancel this action.",
            "action_type": action_type,
            "confirmation_token": str(action_log.confirmation_token),
            "confirmation_summary": summary,
        }

    def execute_confirmed(self, action_log: ChatbotActionLog) -> dict:
        """Execute a previously confirmed action log entry."""
        spec = ACTION_REGISTRY.get(action_log.action_type)
        if not spec:
            action_log.status = ActionLogStatus.FAILED
            action_log.execution_result = {"error": "Unknown action type"}
            action_log.save(update_fields=["status", "execution_result", "updated_at"])
            return {"state": MessageState.FAILED, "reply": "Unknown action type."}

        handler = spec.handler_class(self.user, self.tenant)
        try:
            action_log.status = ActionLogStatus.EXECUTING
            action_log.save(update_fields=["status", "updated_at"])

            result = handler.execute(action_log.resolved_payload)
            action_log.status = ActionLogStatus.EXECUTED
            action_log.entity_id = str(result.get("id", ""))
            action_log.executed_at = timezone.now()
            action_log.execution_result = result
            action_log.result_summary = handler.success_message(result)[:500]
            action_log.save(
                update_fields=[
                    "status",
                    "entity_id",
                    "executed_at",
                    "execution_result",
                    "result_summary",
                    "updated_at",
                ]
            )

            # Mirror to TenantAuditLog
            entity_id_int = 0
            raw_id = result.get("id")
            if raw_id is not None:
                try:
                    entity_id_int = int(raw_id)
                except (ValueError, TypeError):
                    entity_id_int = 0

            TenantAuditLog.objects.create(
                tenant=self.tenant,
                user=self.user,
                action=_derive_audit_action(action_log.action_type),
                module="chatbot",
                entity_type=action_log.entity_type,
                entity_id=entity_id_int,
                summary=(
                    f"Chatbot:{action_log.action_type} — "
                    f"{action_log.original_request[:120]}"
                ),
                payload_after=result,
            )

            return {
                "state": MessageState.COMPLETED,
                "reply": handler.success_message(result),
                "action_type": action_log.action_type,
                "entity_id": action_log.entity_id,
            }

        except Exception as exc:
            logger.exception(
                "Chatbot action execution failed: %s", action_log.action_type
            )
            action_log.status = ActionLogStatus.FAILED
            action_log.execution_result = {"error": str(exc)}
            action_log.error_message = str(exc)
            action_log.save(
                update_fields=["status", "execution_result", "error_message", "updated_at"]
            )
            return {
                "state": MessageState.FAILED,
                "reply": f"The action could not be completed: {exc}",
                "action_type": action_log.action_type,
            }

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _build_history(self, conversation: ChatbotConversation) -> list[dict]:
        msgs = conversation.messages.order_by("-created_at")[:8]
        return [
            {"role": m.role, "content": m.content} for m in reversed(list(msgs))
        ]

    def _get_pending_context(self, conversation: ChatbotConversation) -> dict | None:
        """
        If the last assistant message was missing_info, return its stored
        action_type and extracted_fields so the engine can merge new input.
        """
        last_assistant = (
            conversation.messages.filter(role="assistant")
            .order_by("-created_at")
            .first()
        )
        if last_assistant and last_assistant.state == MessageState.MISSING_INFO:
            return {
                "action_type": last_assistant.action_type,
                "extracted_fields": last_assistant.extracted_fields or {},
            }
        return None

    @staticmethod
    def _help_text() -> str:
        return (
            "Hi! I'm your LOGIMATE assistant. I can help you:\n"
            "- **Create** Air Import HAWBs\n"
            "- **Update** HAWB status (arrived / delivered)\n"
            "- **View** job details and profitability\n"
            "- **List** jobs and shipments\n"
            "- **Get** outstanding invoice statements\n\n"
            "What would you like to do?"
        )
