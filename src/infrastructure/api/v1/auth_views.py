"""
Authentication views for JWT with email-based login.
"""

from django.contrib.auth import authenticate
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView as BaseTokenRefreshView
from rest_framework_simplejwt.views import TokenVerifyView as BaseTokenVerifyView


class LoginSerializer(serializers.Serializer):
    """
    Serializer for email-based login.
    """

    email = serializers.EmailField(required=True, help_text="User email address")
    password = serializers.CharField(
        required=True, write_only=True, style={"input_type": "password"}, help_text="User password"
    )


class TokenResponseSerializer(serializers.Serializer):
    """
    Serializer for JWT token response.
    """

    access = serializers.CharField(help_text="Access token (valid for 1 hour)")
    refresh = serializers.CharField(help_text="Refresh token (valid for 7 days)")
    user = serializers.DictField(help_text="User information")


class LoginView(APIView):
    """
    API endpoint for user login with email and password.
    Returns JWT access and refresh tokens.
    """

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Login with email and password",
        description="Authenticate user with email and password. Returns JWT access and refresh tokens.",
        request=LoginSerializer,
        responses={200: TokenResponseSerializer, 401: None},
        examples=[
            OpenApiExample(
                "Login Example",
                value={"email": "user@example.com", "password": "securepass123"},
                request_only=True,
            ),
            OpenApiExample(
                "Success Response",
                value={
                    "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                    "user": {
                        "id": 1,
                        "username": "john_doe",
                        "email": "user@example.com",
                        "role": "editor",
                    },
                },
                response_only=True,
                status_codes=["200"],
            ),
        ],
        tags=["Authentication"],
    )
    def post(self, request):
        """
        Authenticate user and return JWT tokens.
        """
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        # Authenticate using email (EmailBackend will handle it)
        user = authenticate(request, username=email, password=password)

        if user is None:
            return Response(
                {"error": "Invalid email or password"}, status=status.HTTP_401_UNAUTHORIZED
            )

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "role": user.role,
                    "is_active": user.is_active,
                },
            },
            status=status.HTTP_200_OK,
        )


class TokenRefreshView(BaseTokenRefreshView):
    """
    API endpoint to refresh JWT access token using refresh token.
    """

    @extend_schema(
        summary="Refresh JWT access token",
        description="Use refresh token to obtain a new access token. The refresh token is also rotated.",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "refresh": {
                        "type": "string",
                        "description": "Refresh token obtained from login",
                    }
                },
                "required": ["refresh"],
            }
        },
        responses={
            200: {
                "type": "object",
                "properties": {
                    "access": {"type": "string", "description": "New access token"},
                    "refresh": {
                        "type": "string",
                        "description": "New refresh token (token rotation)",
                    },
                },
            },
            401: None,
        },
        examples=[
            OpenApiExample(
                "Refresh Token Request",
                value={"refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."},
                request_only=True,
            ),
        ],
        tags=["Authentication"],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class TokenVerifyView(BaseTokenVerifyView):
    """
    API endpoint to verify if a JWT token is valid.
    """

    @extend_schema(
        summary="Verify JWT token",
        description="Check if a JWT token is valid and not expired.",
        request={
            "application/json": {
                "type": "object",
                "properties": {
                    "token": {
                        "type": "string",
                        "description": "JWT token to verify (access or refresh)",
                    }
                },
                "required": ["token"],
            }
        },
        responses={
            200: {"description": "Token is valid"},
            401: {"description": "Token is invalid or expired"},
        },
        examples=[
            OpenApiExample(
                "Verify Token Request",
                value={"token": "eyJ0eXAiOiJKV1QiLCJhbGc..."},
                request_only=True,
            ),
        ],
        tags=["Authentication"],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
