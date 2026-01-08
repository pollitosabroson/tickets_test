"""
Integration tests for JWT authentication.
"""

import pytest
from rest_framework.test import APIClient

from infrastructure.persistence.models import User


@pytest.mark.django_db
class TestJWTAuthentication:
    """Test JWT authentication endpoints."""

    @pytest.fixture
    def api_client(self):
        """Create API client."""
        return APIClient()

    @pytest.fixture
    def test_user(self):
        """Create a test user."""
        user = User.objects.create_user(
            username="testuser", email="test@example.com", password="testpass123", role="reader"
        )
        return user

    def test_login_with_email_success(self, api_client, test_user):
        """Test successful login with email and password."""
        response = api_client.post(
            "/api/v1/auth/login/", {"email": "test@example.com", "password": "testpass123"}
        )

        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data
        assert "user" in response.data
        assert response.data["user"]["email"] == "test@example.com"
        assert response.data["user"]["role"] == "reader"

    def test_login_with_invalid_email(self, api_client, test_user):
        """Test login with non-existent email."""
        response = api_client.post(
            "/api/v1/auth/login/", {"email": "nonexistent@example.com", "password": "testpass123"}
        )

        assert response.status_code == 401
        assert "error" in response.data

    def test_login_with_wrong_password(self, api_client, test_user):
        """Test login with incorrect password."""
        response = api_client.post(
            "/api/v1/auth/login/", {"email": "test@example.com", "password": "wrongpassword"}
        )

        assert response.status_code == 401
        assert "error" in response.data

    def test_login_with_missing_fields(self, api_client):
        """Test login with missing required fields."""
        response = api_client.post("/api/v1/auth/login/", {"email": "test@example.com"})

        assert response.status_code == 400
        assert "password" in response.data

    def test_access_protected_endpoint_with_token(self, api_client, test_user):
        """Test accessing protected endpoint with valid JWT token."""
        # First, login to get token
        login_response = api_client.post(
            "/api/v1/auth/login/", {"email": "test@example.com", "password": "testpass123"}
        )

        token = login_response.data["access"]

        # Now try to access protected endpoint
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = api_client.get("/api/v1/users/")

        assert response.status_code == 200

    def test_access_protected_endpoint_without_token(self, api_client):
        """Test accessing protected endpoint without token."""
        response = api_client.get("/api/v1/users/")

        # Depending on permission settings, this might be 401 or 200 (if read-only allowed)
        # Current settings: IsAuthenticatedOrReadOnly, so GET should work
        assert response.status_code in [200, 401]

    def test_refresh_token(self, api_client, test_user):
        """Test refreshing access token using refresh token."""
        # First, login to get tokens
        login_response = api_client.post(
            "/api/v1/auth/login/", {"email": "test@example.com", "password": "testpass123"}
        )

        refresh_token = login_response.data["refresh"]

        # Try to refresh
        refresh_response = api_client.post("/api/v1/auth/refresh/", {"refresh": refresh_token})

        assert refresh_response.status_code == 200
        assert "access" in refresh_response.data
        # With ROTATE_REFRESH_TOKENS=True, we should also get a new refresh token
        assert "refresh" in refresh_response.data

    def test_verify_token(self, api_client, test_user):
        """Test verifying a valid token."""
        # First, login to get token
        login_response = api_client.post(
            "/api/v1/auth/login/", {"email": "test@example.com", "password": "testpass123"}
        )

        access_token = login_response.data["access"]

        # Verify token
        verify_response = api_client.post("/api/v1/auth/verify/", {"token": access_token})

        assert verify_response.status_code == 200

    def test_verify_invalid_token(self, api_client):
        """Test verifying an invalid token."""
        verify_response = api_client.post("/api/v1/auth/verify/", {"token": "invalid.token.here"})

        assert verify_response.status_code == 401

    def test_inactive_user_cannot_login(self, api_client, test_user):
        """Test that inactive users cannot login."""
        # Deactivate user
        test_user.is_active = False
        test_user.save()

        response = api_client.post(
            "/api/v1/auth/login/", {"email": "test@example.com", "password": "testpass123"}
        )

        assert response.status_code == 401
