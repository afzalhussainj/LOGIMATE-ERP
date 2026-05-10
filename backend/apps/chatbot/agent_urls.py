"""URL configuration for the Phase 15 agent API (/api/v1/agent/)."""

from django.urls import path

from apps.chatbot.views_agent import AvailableActionsView

app_name = "agent"

urlpatterns = [
    path("actions/available/", AvailableActionsView.as_view(), name="actions-available"),
]
