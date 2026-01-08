"""
DRF ViewSets for API v1.
"""

from drf_spectacular.utils import OpenApiExample, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.response import Response

from domain.entities.user import UserRole
from domain.services.user_service import UserService
from infrastructure.adapters.repositories.user_repository import DjangoUserRepository
from infrastructure.api.v1.serializers import (
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)


@extend_schema_view(
    list=extend_schema(
        summary="List all users",
        description="Retrieve a list of all users in the system",
        responses={200: UserSerializer(many=True)},
        tags=["Users"],
    ),
    retrieve=extend_schema(
        summary="Get user by ID",
        description="Retrieve detailed information about a specific user",
        responses={200: UserSerializer, 404: None},
        tags=["Users"],
    ),
    create=extend_schema(
        summary="Create new user",
        description="Create a new user with specified role (editor or reader)",
        request=UserCreateSerializer,
        responses={201: UserSerializer, 400: None},
        examples=[
            OpenApiExample(
                "Create Editor",
                value={
                    "username": "john_editor",
                    "email": "john@example.com",
                    "password": "securepass123",
                    "role": "editor",
                },
                request_only=True,
            ),
            OpenApiExample(
                "Create Reader",
                value={
                    "username": "jane_reader",
                    "email": "jane@example.com",
                    "password": "securepass123",
                    "role": "reader",
                },
                request_only=True,
            ),
        ],
        tags=["Users"],
    ),
    update=extend_schema(
        summary="Update user",
        description="Update all fields of an existing user",
        request=UserUpdateSerializer,
        responses={200: UserSerializer, 400: None, 404: None},
        tags=["Users"],
    ),
    partial_update=extend_schema(
        summary="Partially update user",
        description="Update specific fields of an existing user",
        request=UserUpdateSerializer,
        responses={200: UserSerializer, 400: None, 404: None},
        examples=[
            OpenApiExample(
                "Update role to editor",
                value={"role": "editor"},
                request_only=True,
            ),
            OpenApiExample(
                "Update email",
                value={"email": "newemail@example.com"},
                request_only=True,
            ),
            OpenApiExample(
                "Deactivate user",
                value={"is_active": False},
                request_only=True,
            ),
        ],
        tags=["Users"],
    ),
    destroy=extend_schema(
        summary="Delete user",
        description="Delete a user from the system",
        responses={204: None, 404: None},
        tags=["Users"],
    ),
)
class UserViewSet(viewsets.ViewSet):
    """
    ViewSet for User CRUD operations.

    Connects DRF API layer with domain services following hexagonal architecture.
    """

    def __init__(self, **kwargs):
        """Initialize ViewSet with domain service."""
        super().__init__(**kwargs)
        # Dependency injection: create repository and service
        self.user_repository = DjangoUserRepository()
        self.user_service = UserService(self.user_repository)

    def list(self, request):
        """List all users."""
        users = self.user_service.list_users()

        # Convert domain entities to Django models for serialization
        user_data = [
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "date_joined": user.created_at,
                "last_login": user.updated_at,
            }
            for user in users
        ]

        serializer = UserSerializer(user_data, many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        """Get user by ID."""
        try:
            user = self.user_service.get_user_by_id(int(pk))
            if not user:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

            user_data = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "date_joined": user.created_at,
                "last_login": user.updated_at,
            }

            serializer = UserSerializer(user_data)
            return Response(serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def create(self, request):
        """Create new user."""
        serializer = UserCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Call domain service to create user
            user = self.user_service.create_user(
                username=serializer.validated_data["username"],
                email=serializer.validated_data["email"],
                password=serializer.validated_data["password"],
                role=UserRole(serializer.validated_data["role"]),
            )

            user_data = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "date_joined": user.created_at,
                "last_login": user.updated_at,
            }

            response_serializer = UserSerializer(user_data)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, pk=None):
        """Update user (full update)."""
        serializer = UserUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Call domain service to update user
            user = self.user_service.update_user(
                user_id=int(pk),
                username=serializer.validated_data.get("username"),
                email=serializer.validated_data.get("email"),
                password=serializer.validated_data.get("password"),
                role=(
                    UserRole(serializer.validated_data["role"])
                    if "role" in serializer.validated_data
                    else None
                ),
                is_active=serializer.validated_data.get("is_active"),
            )

            user_data = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "date_joined": user.created_at,
                "last_login": user.updated_at,
            }

            response_serializer = UserSerializer(user_data)
            return Response(response_serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        """Partial update user."""
        serializer = UserUpdateSerializer(data=request.data, partial=True)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = self.user_service.update_user(
                user_id=int(pk),
                username=serializer.validated_data.get("username"),
                email=serializer.validated_data.get("email"),
                password=serializer.validated_data.get("password"),
                role=(
                    UserRole(serializer.validated_data["role"])
                    if "role" in serializer.validated_data
                    else None
                ),
                is_active=serializer.validated_data.get("is_active"),
            )

            user_data = {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.role.value,
                "is_active": user.is_active,
                "date_joined": user.created_at,
                "last_login": user.updated_at,
            }

            response_serializer = UserSerializer(user_data)
            return Response(response_serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, pk=None):
        """Delete user."""
        try:
            deleted = self.user_service.delete_user(int(pk))
            if deleted:
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
