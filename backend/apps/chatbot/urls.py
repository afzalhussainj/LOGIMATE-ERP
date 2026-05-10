"""URL configuration for the chatbot module."""

from django.urls import path

from apps.chatbot.views import (
    ChatView,
    ConfirmActionView,
    ConversationDetailView,
    ConversationListView,
)

app_name = "chatbot"

urlpatterns = [
    path("chat", ChatView.as_view(), name="chat"),
    path("confirm", ConfirmActionView.as_view(), name="confirm"),
    path("conversations", ConversationListView.as_view(), name="conversations"),
    path("conversations/<uuid:pk>", ConversationDetailView.as_view(), name="conversation-detail"),
]
