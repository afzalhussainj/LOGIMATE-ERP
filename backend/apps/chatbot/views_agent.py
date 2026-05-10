"""Views for the agent API (Phase 15 registry + Phase 16 chat + Phase 18 confirm)."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chatbot.actions.agent_registry import AGENT_ACTION_REGISTRY
from apps.chatbot.agent_engine import AgentEngine, _parse_confirmation_response
from apps.chatbot.models import (
    ActionLogStatus,
    ChatbotActionLog,
    ChatbotConversation,
    ChatbotMessage,
    MessageState,
)
from apps.chatbot.permissions import ChatbotPermission
from apps.chatbot.serializers import ChatRequestSerializer


class AvailableActionsView(APIView):
    """
    GET /api/v1/agent/actions/available/

    Returns actions the authenticated user is permitted to invoke,
    filtered exclusively by the RBAC system — not by the LLM.
    """

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def get(self, request: Request) -> Response:
        available = AGENT_ACTION_REGISTRY.get_available_for_user(request.user)
        return Response(
            {
                "count": len(available),
                "actions": [a.to_dict() for a in available],
            }
        )


class AgentChatView(APIView):
    """
    POST /api/v1/agent/chat/

    Full Phase 16 message pipeline:
      1. Store user message
      2. Fetch available actions (RBAC-filtered)
      3. Call AI provider for intent extraction (one LLM call)
      4. Permission preflight  (deterministic)
      5. Field preflight       (deterministic)
      6. Route: info | permission_denied | missing_info | confirm_required | completed

    The response always includes `state` and `reply`.
    Sensitive actions also include `confirmation_token`.
    """

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def post(self, request: Request) -> Response:
        ser = ChatRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        user = request.user
        tenant = user.tenant
        message_text: str = ser.validated_data["message"]
        conversation_id = ser.validated_data.get("conversation_id")

        conversation = self._get_or_create(user, tenant, conversation_id, message_text)
        if conversation is None:
            return Response(
                {"error": {"message": "Conversation not found.", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Persist user message
        ChatbotMessage.objects.create(
            conversation=conversation,
            role="user",
            content=message_text,
            state=MessageState.INFO,
        )

        # Run Phase 16 engine (provider injected via default factory)
        engine = AgentEngine(user, tenant)
        result = engine.process_message(conversation, message_text)

        # Persist assistant reply
        assistant_msg = ChatbotMessage.objects.create(
            conversation=conversation,
            role="assistant",
            content=result["reply"],
            state=result["state"],
            action_type=result.get("action_key"),
            extracted_fields=result.get("extracted_payload"),
            missing_fields=result.get("missing_fields"),
        )

        # Link action log to message when one was created
        if result.get("confirmation_token"):
            ChatbotActionLog.objects.filter(
                confirmation_token=result["confirmation_token"]
            ).update(message=assistant_msg)

        return Response(
            {
                "conversation_id": str(conversation.id),
                "message_id": str(assistant_msg.id),
                "reply": result["reply"],
                "state": result["state"],
                "action_key": result.get("action_key"),
                "missing_fields": result.get("missing_fields"),
                "extracted_payload": result.get("extracted_payload"),
                "confirmation_token": result.get("confirmation_token"),
                "confirmation_summary": result.get("confirmation_summary"),
            },
            status=status.HTTP_200_OK,
        )

    @staticmethod
    def _get_or_create(user, tenant, conversation_id, message_text):
        if conversation_id:
            try:
                return ChatbotConversation.objects.get(
                    id=conversation_id, tenant=tenant, user=user
                )
            except ChatbotConversation.DoesNotExist:
                return None
        title = message_text[:60].strip()
        return ChatbotConversation.objects.create(
            tenant=tenant, user=user, title=title
        )


class AgentActionConfirmView(APIView):
    """
    POST /api/v1/agent/actions/{pk}/confirm/

    Explicitly confirm or reject a pending sensitive action by its UUID.
    Idempotent: repeated calls on an already-processed action return its current state.

    Request body: {"message": "yes"}  or  {"message": "no"}
    """

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def post(self, request: Request, pk: str) -> Response:
        try:
            action_log = ChatbotActionLog.objects.get(
                id=pk,
                tenant=request.user.tenant,
                user=request.user,
            )
        except (ChatbotActionLog.DoesNotExist, Exception):
            return Response(
                {"error": {"message": "Action not found.", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        message_text = (request.data.get("message") or "").strip()
        if not message_text:
            return Response(
                {"error": {"message": "message is required.", "code": "invalid"}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Idempotent: already processed
        if action_log.status not in (ActionLogStatus.PENDING,):
            return Response(
                {
                    "state": action_log.status,
                    "reply": f"This action has already been {action_log.get_status_display().lower()}.",
                },
                status=status.HTTP_200_OK,
            )

        engine = AgentEngine(request.user, request.user.tenant)
        result = engine._handle_confirmation_response(message_text, action_log)

        return Response(result, status=status.HTTP_200_OK)
