from django.contrib import admin

from apps.chatbot.models import ChatbotActionLog, ChatbotConversation, ChatbotMessage


@admin.register(ChatbotConversation)
class ChatbotConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "tenant", "user", "status", "created_at", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "user__email", "tenant__name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ChatbotMessage)
class ChatbotMessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "role", "state", "action_type", "created_at")
    list_filter = ("role", "state")
    search_fields = ("content", "action_type")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ChatbotActionLog)
class ChatbotActionLogAdmin(admin.ModelAdmin):
    list_display = (
        "action_type",
        "tenant",
        "user",
        "status",
        "module",
        "entity_type",
        "entity_id",
        "created_at",
    )
    list_filter = ("status", "module", "action_type")
    search_fields = ("action_type", "entity_id", "original_request", "user__email")
    readonly_fields = (
        "id",
        "confirmation_token",
        "created_at",
        "updated_at",
        "approved_at",
        "executed_at",
    )
