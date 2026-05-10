"""Chatbot API views."""

from __future__ import annotations

import logging

from django.utils import timezone
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chatbot.engine import ChatbotEngine
from apps.chatbot.models import (
    ActionLogStatus,
    ChatbotActionLog,
    ChatbotConversation,
    ChatbotMessage,
    MessageState,
)
from apps.chatbot.permissions import ChatbotPermission
from apps.chatbot.serializers import (
    ChatRequestSerializer,
    ConversationDetailSerializer,
    ConversationListSerializer,
    ConfirmRequestSerializer,
)

logger = logging.getLogger(__name__)


class ChatView(APIView):
    """
    POST /tenant/chatbot/chat/

    Send a message; receive a structured reply with a state machine state.
    Creates a new conversation when conversation_id is omitted.
    """

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def post(self, request):
        ser = ChatRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        user = request.user
        tenant = user.tenant
        message_text: str = ser.validated_data["message"]
        conversation_id = ser.validated_data.get("conversation_id")

        # Get or create conversation
        conversation = self._get_or_create_conversation(
            user, tenant, conversation_id, message_text
        )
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

        # Run engine
        engine = ChatbotEngine(user, tenant)
        result = engine.process(conversation, message_text)

        # Persist assistant reply
        assistant_msg = ChatbotMessage.objects.create(
            conversation=conversation,
            role="assistant",
            content=result["reply"],
            state=result["state"],
            action_type=result.get("action_type"),
            extracted_fields=result.get("extracted_fields"),
            missing_fields=result.get("missing_fields"),
        )

        # Link action log to message if one was created
        if result.get("confirmation_token"):
            try:
                ChatbotActionLog.objects.filter(
                    confirmation_token=result["confirmation_token"]
                ).update(message=assistant_msg)
            except Exception:
                pass

        return Response(
            {
                "conversation_id": str(conversation.id),
                "message_id": str(assistant_msg.id),
                "reply": result["reply"],
                "state": result["state"],
                "action_type": result.get("action_type"),
                "missing_fields": result.get("missing_fields"),
                "extracted_fields": result.get("extracted_fields"),
                "confirmation_token": result.get("confirmation_token"),
                "confirmation_summary": result.get("confirmation_summary"),
            },
            status=status.HTTP_200_OK,
        )

    @staticmethod
    def _get_or_create_conversation(user, tenant, conversation_id, message_text):
        if conversation_id:
            try:
                return ChatbotConversation.objects.get(
                    id=conversation_id, tenant=tenant, user=user
                )
            except ChatbotConversation.DoesNotExist:
                return None
        # Auto-title from the first 60 chars of the first message
        title = message_text[:60].strip()
        return ChatbotConversation.objects.create(
            tenant=tenant, user=user, title=title
        )


class ConfirmActionView(APIView):
    """
    POST /tenant/chatbot/confirm/

    Confirm or cancel a pending sensitive action.
    """

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def post(self, request):
        ser = ConfirmRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        token = ser.validated_data["confirmation_token"]
        confirmed: bool = ser.validated_data["confirmed"]

        try:
            action_log = ChatbotActionLog.objects.select_related(
                "tenant", "user", "conversation"
            ).get(
                confirmation_token=token,
                tenant=request.user.tenant,
                user=request.user,
                status=ActionLogStatus.PENDING,
            )
        except ChatbotActionLog.DoesNotExist:
            return Response(
                {
                    "error": {
                        "message": "Confirmation token not found or already processed.",
                        "code": "not_found",
                    }
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if not confirmed:
            action_log.status = ActionLogStatus.CANCELLED
            action_log.save(update_fields=["status", "updated_at"])

            reply_msg = ChatbotMessage.objects.create(
                conversation=action_log.conversation,
                role="assistant",
                content="Action cancelled.",
                state=MessageState.INFO,
                action_type=action_log.action_type,
            )
            return Response(
                {
                    "conversation_id": str(action_log.conversation_id),
                    "message_id": str(reply_msg.id),
                    "state": MessageState.INFO,
                    "reply": "Action cancelled.",
                    "action_type": action_log.action_type,
                }
            )

        # Mark confirmed
        action_log.status = ActionLogStatus.CONFIRMED
        action_log.approved_at = timezone.now()
        action_log.approved_by = request.user
        action_log.save(update_fields=["status", "approved_at", "approved_by", "updated_at"])

        engine = ChatbotEngine(request.user, request.user.tenant)
        result = engine.execute_confirmed(action_log)

        reply_msg = ChatbotMessage.objects.create(
            conversation=action_log.conversation,
            role="assistant",
            content=result["reply"],
            state=result["state"],
            action_type=result.get("action_type"),
        )

        return Response(
            {
                "conversation_id": str(action_log.conversation_id),
                "message_id": str(reply_msg.id),
                "state": result["state"],
                "reply": result["reply"],
                "action_type": result.get("action_type"),
                "entity_id": result.get("entity_id"),
            }
        )


class ConversationListView(APIView):
    """GET /tenant/chatbot/conversations/ — list conversations for the current user."""

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def get(self, request):
        qs = ChatbotConversation.objects.filter(
            tenant=request.user.tenant, user=request.user
        ).order_by("-updated_at")

        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(qs, request)
        ser = ConversationListSerializer(page, many=True)
        return paginator.get_paginated_response(ser.data)


class ConversationDetailView(APIView):
    """GET /tenant/chatbot/conversations/{id}/ — full conversation with all messages."""

    permission_classes = [IsAuthenticated, ChatbotPermission]

    def get(self, request, pk):
        try:
            conversation = ChatbotConversation.objects.prefetch_related(
                "messages"
            ).get(id=pk, tenant=request.user.tenant, user=request.user)
        except ChatbotConversation.DoesNotExist:
            return Response(
                {"error": {"message": "Not found.", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )
        ser = ConversationDetailSerializer(conversation)
        return Response(ser.data)

    def delete(self, request, pk):
        try:
            conversation = ChatbotConversation.objects.get(
                id=pk, tenant=request.user.tenant, user=request.user
            )
        except ChatbotConversation.DoesNotExist:
            return Response(
                {"error": {"message": "Not found.", "code": "not_found"}},
                status=status.HTTP_404_NOT_FOUND,
            )
        conversation.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
