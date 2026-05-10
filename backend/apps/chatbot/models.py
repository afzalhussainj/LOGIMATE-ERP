"""Chatbot conversation, message, and action audit models."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.common.models import TimestampedModel
from apps.tenants.models import Tenant


class MessageState(models.TextChoices):
    INFO = "info", "Info"
    THINKING = "thinking", "Thinking"
    PERMISSION_DENIED = "permission_denied", "Permission Denied"
    MISSING_INFO = "missing_info", "Missing Info"
    CONFIRM_REQUIRED = "confirm_required", "Confirm Required"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class ActionLogStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING = "pending_confirmation", "Pending Confirmation"
    CONFIRMED = "confirmed", "Confirmed"
    EXECUTING = "executing", "Executing"
    EXECUTED = "executed", "Executed"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class ConversationStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"


class ChatbotConversation(TimestampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE, related_name="chatbot_conversations"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chatbot_conversations",
    )
    title = models.CharField(max_length=255, blank=True)
    status = models.CharField(
        max_length=16,
        choices=ConversationStatus.choices,
        default=ConversationStatus.ACTIVE,
        db_index=True,
    )

    class Meta:
        db_table = "chatbot_conversations"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "user", "created_at"]),
        ]


class ChatbotMessage(TimestampedModel):
    ROLE_CHOICES = [("user", "User"), ("assistant", "Assistant")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        ChatbotConversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=16, choices=ROLE_CHOICES)
    content = models.TextField()
    state = models.CharField(
        max_length=32,
        choices=MessageState.choices,
        default=MessageState.INFO,
    )
    action_type = models.CharField(max_length=64, null=True, blank=True, db_index=True)
    extracted_fields = models.JSONField(null=True, blank=True)
    missing_fields = models.JSONField(null=True, blank=True)
    metadata = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "chatbot_messages"
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["conversation", "created_at"]),
        ]


class ChatbotActionLog(TimestampedModel):
    """Immutable audit record for every AI-triggered write operation."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE, related_name="chatbot_action_logs"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chatbot_action_logs",
    )
    conversation = models.ForeignKey(
        ChatbotConversation, on_delete=models.CASCADE, related_name="action_logs"
    )
    message = models.ForeignKey(
        ChatbotMessage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="action_logs",
    )

    # Action metadata
    action_type = models.CharField(max_length=64, db_index=True)
    module = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=64, null=True, blank=True)

    # Full audit trail per requirement
    original_request = models.TextField()
    resolved_payload = models.JSONField(default=dict)
    confirmation_text = models.TextField(blank=True)
    confirmation_token = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)

    # Lifecycle
    status = models.CharField(
        max_length=32,
        choices=ActionLogStatus.choices,
        default=ActionLogStatus.PENDING,
        db_index=True,
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chatbot_approved_actions",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    execution_result = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")
    result_summary = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "chatbot_action_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status", "created_at"]),
            models.Index(fields=["confirmation_token"]),
        ]
