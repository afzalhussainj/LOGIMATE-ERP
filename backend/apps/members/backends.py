"""
Custom authentication backend for multi-field authentication.
Supports login with either email or username.
"""
from django.contrib.auth.backends import ModelBackend

from apps.members.models import User


class EmailOrUsernameBackend(ModelBackend):
    """
    Custom backend that allows authentication with either email or username.
    """

    def authenticate(self, request, email=None, username=None, password=None, **kwargs):
        """
        Authenticate user with email or username.
        """
        if not password:
            return None

        # Try to authenticate with email
        if email:
            try:
                user = User.objects.get(email=email)
                if user.check_password(password) and self.user_can_authenticate(user):
                    return user
            except User.DoesNotExist:
                pass

        # Try to authenticate with username
        if username:
            try:
                user = User.objects.get(username=username)
                if user.check_password(password) and self.user_can_authenticate(user):
                    return user
            except User.DoesNotExist:
                pass

        return None

    def get_user(self, user_id):
        """
        Get user by ID.
        """
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
