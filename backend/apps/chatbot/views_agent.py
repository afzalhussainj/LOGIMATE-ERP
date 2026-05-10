"""Views for the Phase 15 agent action registry API."""

from __future__ import annotations

from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chatbot.actions.agent_registry import AGENT_ACTION_REGISTRY
from apps.chatbot.permissions import ChatbotPermission


class AvailableActionsView(APIView):
    """
    GET /api/v1/agent/actions/available/

    Returns the actions the authenticated user is permitted to invoke,
    derived entirely from the RBAC system — the LLM never filters this.

    Response shape:
      {
        "count": <int>,
        "actions": [<AgentActionDefinition.to_dict()>, ...]
      }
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
