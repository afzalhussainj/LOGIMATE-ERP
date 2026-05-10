"""Serializers for chatbot API request/response payloads."""

from __future__ import annotations

from rest_framework import serializers

from apps.chatbot.models import ChatbotActionLog, ChatbotConversation, ChatbotMessage


class ChatRequestSerializer(serializers.Serializer):
    conversation_id = serializers.UUIDField(required=False, allow_null=True)
    message = serializers.CharField(min_length=1, max_length=4000, trim_whitespace=True)


class ConfirmRequestSerializer(serializers.Serializer):
    confirmation_token = serializers.UUIDField()
    confirmed = serializers.BooleanField()


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatbotMessage
        fields = [
            "id",
            "role",
            "content",
            "state",
            "action_type",
            "extracted_fields",
            "missing_fields",
            "metadata",
            "created_at",
        ]


class ConversationListSerializer(serializers.ModelSerializer):
    message_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatbotConversation
        fields = ["id", "title", "status", "message_count", "last_message", "created_at", "updated_at"]

    def get_message_count(self, obj):
        return obj.messages.count()

    def get_last_message(self, obj):
        last = obj.messages.order_by("-created_at").first()
        return last.content[:120] if last else None


class ConversationDetailSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatbotConversation
        fields = ["id", "title", "status", "messages", "created_at", "updated_at"]


class ChatResponseSerializer(serializers.Serializer):
    conversation_id = serializers.UUIDField()
    message_id = serializers.UUIDField()
    reply = serializers.CharField()
    state = serializers.CharField()
    action_type = serializers.CharField(allow_null=True)
    missing_fields = serializers.ListField(allow_null=True)
    extracted_fields = serializers.DictField(allow_null=True)
    confirmation_token = serializers.UUIDField(allow_null=True)
    confirmation_summary = serializers.CharField(allow_null=True)
