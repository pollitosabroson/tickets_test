"""
Custom authentication backend for email-based login.
"""

from django.contrib.auth.backends import ModelBackend

from infrastructure.persistence.models import User


class EmailBackend(ModelBackend):
    """
    Custom authentication backend that allows users to log in with email instead of username.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Authenticate user using email and password.

        Args:
            request: HTTP request
            username: Email address (despite the parameter name)
            password: User's password

        Returns:
            User instance if authentication successful, None otherwise
        """
        # Try to get user by email
        try:
            user = User.objects.get(email=username)
        except User.DoesNotExist:
            # Run the default password hasher once to reduce timing attacks
            User().set_password(password)
            return None

        # Check password
        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None
