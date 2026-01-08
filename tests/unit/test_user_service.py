"""
Unit tests for UserService domain logic.
Uses mocks to isolate from infrastructure.
"""

from unittest.mock import Mock

import pytest

from domain.entities.user import User, UserRole
from domain.services.user_service import UserService


class TestUserService:
    """Test UserService business logic."""

    @pytest.fixture
    def mock_repository(self):
        """Create a mock repository."""
        return Mock()

    @pytest.fixture
    def user_service(self, mock_repository):
        """Create UserService with mock repository."""
        return UserService(mock_repository)

    def test_create_user_success(self, user_service, mock_repository):
        """Test successful user creation."""
        # Arrange
        mock_repository.get_by_username.return_value = None
        mock_repository.get_by_email.return_value = None
        mock_repository.create.return_value = User(
            id=1,
            username="newuser",
            email="new@example.com",
            password="hashedpass",
            role=UserRole.READER,
        )

        # Act
        user = user_service.create_user(
            username="newuser",
            email="new@example.com",
            password="password123",
            role=UserRole.READER,
        )

        # Assert
        assert user.id == 1
        assert user.username == "newuser"
        mock_repository.get_by_username.assert_called_once_with("newuser")
        mock_repository.get_by_email.assert_called_once_with("new@example.com")
        mock_repository.create.assert_called_once()

    def test_create_user_duplicate_username(self, user_service, mock_repository):
        """Test that creating user with duplicate username fails."""
        # Arrange
        existing_user = User(
            id=1,
            username="existing",
            email="existing@example.com",
            password="hashedpass",
            role=UserRole.READER,
        )
        mock_repository.get_by_username.return_value = existing_user

        # Act & Assert
        with pytest.raises(ValueError, match="Username 'existing' already exists"):
            user_service.create_user(
                username="existing",
                email="new@example.com",
                password="password123",
                role=UserRole.READER,
            )

        mock_repository.create.assert_not_called()

    def test_create_user_duplicate_email(self, user_service, mock_repository):
        """Test that creating user with duplicate email fails."""
        # Arrange
        existing_user = User(
            id=1,
            username="existing",
            email="existing@example.com",
            password="hashedpass",
            role=UserRole.READER,
        )
        mock_repository.get_by_username.return_value = None
        mock_repository.get_by_email.return_value = existing_user

        # Act & Assert
        with pytest.raises(ValueError, match="Email 'existing@example.com' already exists"):
            user_service.create_user(
                username="newuser",
                email="existing@example.com",
                password="password123",
                role=UserRole.READER,
            )

        mock_repository.create.assert_not_called()

    def test_get_user_by_id(self, user_service, mock_repository):
        """Test getting user by ID."""
        # Arrange
        expected_user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            password="hashedpass",
            role=UserRole.EDITOR,
        )
        mock_repository.get_by_id.return_value = expected_user

        # Act
        user = user_service.get_user_by_id(1)

        # Assert
        assert user == expected_user
        mock_repository.get_by_id.assert_called_once_with(1)

    def test_get_user_by_username(self, user_service, mock_repository):
        """Test getting user by username."""
        # Arrange
        expected_user = User(
            id=1,
            username="testuser",
            email="test@example.com",
            password="hashedpass",
            role=UserRole.READER,
        )
        mock_repository.get_by_username.return_value = expected_user

        # Act
        user = user_service.get_user_by_username("testuser")

        # Assert
        assert user == expected_user
        mock_repository.get_by_username.assert_called_once_with("testuser")

    def test_list_users(self, user_service, mock_repository):
        """Test listing all users."""
        # Arrange
        users_list = [
            User(
                id=1,
                username="user1",
                email="user1@test.com",
                password="pass",
                role=UserRole.READER,
            ),
            User(
                id=2,
                username="user2",
                email="user2@test.com",
                password="pass",
                role=UserRole.EDITOR,
            ),
        ]
        mock_repository.list_all.return_value = users_list

        # Act
        result = user_service.list_users()

        # Assert
        assert result == users_list
        mock_repository.list_all.assert_called_once()

    def test_update_user_success(self, user_service, mock_repository):
        """Test successful user update."""
        # Arrange
        existing_user = User(
            id=1,
            username="oldname",
            email="old@example.com",
            password="hashedpass",
            role=UserRole.READER,
        )
        mock_repository.get_by_id.return_value = existing_user
        mock_repository.get_by_username.return_value = None
        mock_repository.update.return_value = User(
            id=1,
            username="newname",
            email="old@example.com",
            password="hashedpass",
            role=UserRole.EDITOR,
        )

        # Act
        updated_user = user_service.update_user(user_id=1, username="newname", role=UserRole.EDITOR)

        # Assert
        assert updated_user.username == "newname"
        assert updated_user.role == UserRole.EDITOR
        mock_repository.update.assert_called_once()

    def test_update_user_not_found(self, user_service, mock_repository):
        """Test updating non-existent user fails."""
        # Arrange
        mock_repository.get_by_id.return_value = None

        # Act & Assert
        with pytest.raises(ValueError, match="User with ID 999 not found"):
            user_service.update_user(user_id=999, username="newname")

    def test_update_user_duplicate_username(self, user_service, mock_repository):
        """Test updating to duplicate username fails."""
        # Arrange
        existing_user = User(
            id=1, username="user1", email="user1@test.com", password="pass", role=UserRole.READER
        )
        other_user = User(
            id=2, username="user2", email="user2@test.com", password="pass", role=UserRole.READER
        )
        mock_repository.get_by_id.return_value = existing_user
        mock_repository.get_by_username.return_value = other_user

        # Act & Assert
        with pytest.raises(ValueError, match="Username 'user2' already exists"):
            user_service.update_user(user_id=1, username="user2")

    def test_delete_user_success(self, user_service, mock_repository):
        """Test successful user deletion."""
        # Arrange
        mock_repository.delete.return_value = True

        # Act
        result = user_service.delete_user(1)

        # Assert
        assert result is True
        mock_repository.delete.assert_called_once_with(1)

    def test_delete_user_not_found(self, user_service, mock_repository):
        """Test deleting non-existent user returns False."""
        # Arrange
        mock_repository.delete.return_value = False

        # Act
        result = user_service.delete_user(999)

        # Assert
        assert result is False
        mock_repository.delete.assert_called_once_with(999)
