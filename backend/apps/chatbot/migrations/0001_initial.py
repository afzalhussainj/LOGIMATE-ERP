"""Initial migration for the chatbot app."""

from __future__ import annotations

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("tenants", "0002_tenantsettings"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # ── ChatbotConversation ────────────────────────────────────── #
        migrations.CreateModel(
            name="ChatbotConversation",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("title", models.CharField(blank=True, max_length=255)),
                (
                    "tenant",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="chatbot_conversations",
                        to="tenants.tenant",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="chatbot_conversations",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "chatbot_conversations",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="chatbotconversation",
            index=models.Index(
                fields=["tenant", "user", "created_at"],
                name="chatbot_conv_tenant_user_idx",
            ),
        ),
        # ── ChatbotMessage ─────────────────────────────────────────── #
        migrations.CreateModel(
            name="ChatbotMessage",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "role",
                    models.CharField(
                        choices=[("user", "User"), ("assistant", "Assistant")],
                        max_length=16,
                    ),
                ),
                ("content", models.TextField()),
                (
                    "state",
                    models.CharField(
                        choices=[
                            ("info", "Info"),
                            ("thinking", "Thinking"),
                            ("permission_denied", "Permission Denied"),
                            ("missing_info", "Missing Info"),
                            ("confirm_required", "Confirm Required"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        default="info",
                        max_length=32,
                    ),
                ),
                (
                    "action_type",
                    models.CharField(
                        blank=True, db_index=True, max_length=64, null=True
                    ),
                ),
                ("extracted_fields", models.JSONField(blank=True, null=True)),
                ("missing_fields", models.JSONField(blank=True, null=True)),
                (
                    "conversation",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="messages",
                        to="chatbot.chatbotconversation",
                    ),
                ),
            ],
            options={
                "db_table": "chatbot_messages",
                "ordering": ["created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="chatbotmessage",
            index=models.Index(
                fields=["conversation", "created_at"],
                name="chatbot_msg_conv_time_idx",
            ),
        ),
        # ── ChatbotActionLog ───────────────────────────────────────── #
        migrations.CreateModel(
            name="ChatbotActionLog",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("action_type", models.CharField(db_index=True, max_length=64)),
                ("module", models.CharField(db_index=True, max_length=64)),
                ("entity_type", models.CharField(max_length=64)),
                ("entity_id", models.CharField(blank=True, max_length=64, null=True)),
                ("original_request", models.TextField()),
                ("resolved_payload", models.JSONField(default=dict)),
                ("confirmation_text", models.TextField(blank=True)),
                (
                    "confirmation_token",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, unique=True
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending_confirmation", "Pending Confirmation"),
                            ("confirmed", "Confirmed"),
                            ("executed", "Executed"),
                            ("failed", "Failed"),
                            ("cancelled", "Cancelled"),
                        ],
                        db_index=True,
                        default="pending_confirmation",
                        max_length=32,
                    ),
                ),
                ("approved_at", models.DateTimeField(blank=True, null=True)),
                ("executed_at", models.DateTimeField(blank=True, null=True)),
                ("execution_result", models.JSONField(blank=True, null=True)),
                (
                    "tenant",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="chatbot_action_logs",
                        to="tenants.tenant",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="chatbot_action_logs",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "conversation",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="action_logs",
                        to="chatbot.chatbotconversation",
                    ),
                ),
                (
                    "message",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="action_logs",
                        to="chatbot.chatbotmessage",
                    ),
                ),
            ],
            options={
                "db_table": "chatbot_action_logs",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="chatbotactionlog",
            index=models.Index(
                fields=["tenant", "status", "created_at"],
                name="chatbot_log_tenant_status_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="chatbotactionlog",
            index=models.Index(
                fields=["confirmation_token"],
                name="chatbot_log_token_idx",
            ),
        ),
    ]
