"""Phase 14 enhancements: conversation status, message metadata, action log audit fields."""

from __future__ import annotations

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("chatbot", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # ChatbotConversation.status
        migrations.AddField(
            model_name="chatbotconversation",
            name="status",
            field=models.CharField(
                choices=[("active", "Active"), ("archived", "Archived")],
                db_index=True,
                default="active",
                max_length=16,
            ),
        ),
        # ChatbotMessage.metadata
        migrations.AddField(
            model_name="chatbotmessage",
            name="metadata",
            field=models.JSONField(blank=True, null=True),
        ),
        # ChatbotActionLog.approved_by
        migrations.AddField(
            model_name="chatbotactionlog",
            name="approved_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="chatbot_approved_actions",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        # ChatbotActionLog.error_message
        migrations.AddField(
            model_name="chatbotactionlog",
            name="error_message",
            field=models.TextField(blank=True, default=""),
        ),
        # ChatbotActionLog.result_summary
        migrations.AddField(
            model_name="chatbotactionlog",
            name="result_summary",
            field=models.CharField(blank=True, default="", max_length=500),
        ),
        # Expand ActionLogStatus choices (no DB change needed — CharField stores raw value)
        migrations.AlterField(
            model_name="chatbotactionlog",
            name="status",
            field=models.CharField(
                choices=[
                    ("draft", "Draft"),
                    ("pending_confirmation", "Pending Confirmation"),
                    ("confirmed", "Confirmed"),
                    ("executing", "Executing"),
                    ("executed", "Executed"),
                    ("failed", "Failed"),
                    ("cancelled", "Cancelled"),
                ],
                db_index=True,
                default="pending_confirmation",
                max_length=32,
            ),
        ),
    ]
