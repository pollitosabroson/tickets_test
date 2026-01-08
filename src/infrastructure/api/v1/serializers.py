"""
DRF Serializers for API v1.
"""

from rest_framework import serializers

from infrastructure.persistence.models import User


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model (read operations).
    """

    role = serializers.ChoiceField(
        choices=["editor", "reader"],
        help_text="User role: editor (can create/update content) or reader (can only view)",
    )

    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "is_active", "date_joined", "last_login"]
        read_only_fields = ["id", "date_joined", "last_login"]

    def to_representation(self, instance):
        """Customize output representation."""
        representation = super().to_representation(instance)
        # Handle case when instance is a dict (from ViewSet)
        if isinstance(instance, dict):
            return instance
        return representation


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new users.
    """

    username = serializers.CharField(
        max_length=150,
        help_text="Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.",
    )
    email = serializers.EmailField(help_text="Valid email address")
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={"input_type": "password"},
        help_text="Password must be at least 8 characters",
    )
    role = serializers.ChoiceField(
        choices=["editor", "reader"],
        help_text="User role: editor (can create/update content) or reader (can only view)",
    )

    class Meta:
        model = User
        fields = ["username", "email", "password", "role"]

    def validate_username(self, value: str) -> str:
        """Validate username is not empty."""
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError("Username cannot be empty")
        return value

    def validate_email(self, value: str) -> str:
        """Validate email format."""
        if not value or "@" not in value:
            raise serializers.ValidationError("Invalid email format")
        return value


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating existing users.
    All fields are optional for partial updates.
    """

    username = serializers.CharField(
        max_length=150,
        required=False,
        help_text="Optional. 150 characters or fewer. Letters, digits and @/./+/-/_ only.",
    )
    email = serializers.EmailField(required=False, help_text="Optional. Valid email address")
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        required=False,
        style={"input_type": "password"},
        help_text="Optional. Password must be at least 8 characters",
    )
    role = serializers.ChoiceField(
        choices=["editor", "reader"],
        required=False,
        help_text="Optional. User role: editor or reader",
    )
    is_active = serializers.BooleanField(
        required=False,
        help_text="Optional. Designates whether this user should be treated as active",
    )

    class Meta:
        model = User
        fields = ["username", "email", "password", "role", "is_active"]
