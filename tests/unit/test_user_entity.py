"""
Unit tests for User domain entity.
"""

import pytest

from domain.entities.user import User, UserRole


class TestUserEntity:
    """Test User entity creation and validation."""

    def test_create_valid_user(self):
        """Test creating a valid user."""
        user = User(
            username="testuser",
            email="test@example.com",
            password="password123",
            role=UserRole.READER,
        )

        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.password == "password123"
        assert user.role == UserRole.READER
        assert user.is_active is True
        assert user.id is None

    def test_create_user_with_id(self):
        """Test creating a user with ID."""
        user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            password="password123",
            role=UserRole.EDITOR,
        )

        assert user.id == 1
        assert user.role == UserRole.EDITOR

    def test_empty_username_raises_error(self):
        """Test that empty username raises ValueError."""
        with pytest.raises(ValueError, match="Username cannot be empty"):
            User(
                username="", email="test@example.com", password="password123", role=UserRole.READER
            )

    def test_whitespace_username_raises_error(self):
        """Test that whitespace-only username raises ValueError."""
        with pytest.raises(ValueError, match="Username cannot be empty"):
            User(
                username="   ",
                email="test@example.com",
                password="password123",
                role=UserRole.READER,
            )

    def test_invalid_email_raises_error(self):
        """Test that invalid email raises ValueError."""
        with pytest.raises(ValueError, match="Invalid email format"):
            User(
                username="testuser",
                email="invalidemail",
                password="password123",
                role=UserRole.READER,
            )

    def test_empty_email_raises_error(self):
        """Test that empty email raises ValueError."""
        with pytest.raises(ValueError, match="Invalid email format"):
            User(username="testuser", email="", password="password123", role=UserRole.READER)

    def test_short_password_raises_error(self):
        """Test that password shorter than 8 chars raises ValueError."""
        with pytest.raises(ValueError, match="Password must be at least 8 characters"):
            User(
                username="testuser",
                email="test@example.com",
                password="short",
                role=UserRole.READER,
            )

    def test_empty_password_raises_error(self):
        """Test that empty password raises ValueError."""
        with pytest.raises(ValueError, match="Password must be at least 8 characters"):
            User(username="testuser", email="test@example.com", password="", role=UserRole.READER)

    def test_is_editor_method(self):
        """Test is_editor method."""
        editor = User(
            username="editor",
            email="editor@example.com",
            password="password123",
            role=UserRole.EDITOR,
        )

        reader = User(
            username="reader",
            email="reader@example.com",
            password="password123",
            role=UserRole.READER,
        )

        assert editor.is_editor() is True
        assert reader.is_editor() is False

    def test_is_reader_method(self):
        """Test is_reader method."""
        editor = User(
            username="editor",
            email="editor@example.com",
            password="password123",
            role=UserRole.EDITOR,
        )

        reader = User(
            username="reader",
            email="reader@example.com",
            password="password123",
            role=UserRole.READER,
        )

        assert editor.is_reader() is False
        assert reader.is_reader() is True
