"""URL configuration for the agent API (/api/v1/agent/)."""

from django.urls import path

from apps.chatbot.views_agent import (
    AgentActionConfirmView,
    AgentChatView,
    AvailableActionsView,
)

app_name = "agent"

urlpatterns = [
    path("actions/available/", AvailableActionsView.as_view(), name="actions-available"),
    path("actions/<str:pk>/confirm/", AgentActionConfirmView.as_view(), name="action-confirm"),
    path("chat/", AgentChatView.as_view(), name="chat"),
]
