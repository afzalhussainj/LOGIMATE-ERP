"""RBAC permission class for chatbot endpoints."""

from __future__ import annotations

from rest_framework import permissions

from apps.foundation.permissions import user_has_permission_key


class ChatbotPermission(permissions.BasePermission):
    """Allow TENANT_OWNER unconditionally; require chatbot.chat.use for TENANT_USER."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user.is_authenticated:
            return False
        if getattr(user, "account_type", None) == "PLATFORM_OWNER":
            return False
        if not getattr(user, "tenant_id", None):
            return False
        if user.account_type == "TENANT_OWNER":
            return True
        return user_has_permission_key(user, "chatbot.chat.use")
