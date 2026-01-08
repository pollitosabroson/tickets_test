"""
User domain service.
Contains business logic for user management.
"""

from typing import List, Optional

from domain.entities.user import User, UserRole
from domain.ports.user_repository import UserRepository


class UserService:
    """
    User domain service.

    Encapsulates business logic for user operations.
    """

    def __init__(self, user_repository: UserRepository) -> None:
        """
        Initialize service with repository dependency.

        Args:
            user_repository: Repository implementation for user persistence
        """
        self.user_repository = user_repository

    def create_user(self, username: str, email: str, password: str, role: UserRole) -> User:
        """
        Create a new user.

        Business rules:
        - Username must be unique
        - Email must be unique
        - Password must meet minimum requirements (validated in entity)

        Args:
            username: User's username
            email: User's email
            password: User's password (will be hashed by infrastructure)
            role: User's role (EDITOR or READER)

        Returns:
            Created user entity

        Raises:
            ValueError: If username or email already exists
        """
        # Check if username already exists
        existing_user = self.user_repository.get_by_username(username)
        if existing_user:
            raise ValueError(f"Username '{username}' already exists")

        # Check if email already exists
        existing_email = self.user_repository.get_by_email(email)
        if existing_email:
            raise ValueError(f"Email '{email}' already exists")

        # Create user entity (validation happens in __post_init__)
        user = User(username=username, email=email, password=password, role=role)

        # Persist user
        return self.user_repository.create(user)

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User identifier

        Returns:
            User entity or None if not found
        """
        return self.user_repository.get_by_id(user_id)

    def get_user_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.

        Args:
            username: Username to search

        Returns:
            User entity or None if not found
        """
        return self.user_repository.get_by_username(username)

    def list_users(self) -> List[User]:
        """
        List all users.

        Returns:
            List of all users
        """
        return self.user_repository.list_all()

    def update_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        email: Optional[str] = None,
        password: Optional[str] = None,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
    ) -> User:
        """
        Update user information.

        Business rules:
        - User must exist
        - If username changes, new username must be unique
        - If email changes, new email must be unique

        Args:
            user_id: User identifier
            username: New username (optional)
            email: New email (optional)
            password: New password (optional)
            role: New role (optional)
            is_active: New active status (optional)

        Returns:
            Updated user entity

        Raises:
            ValueError: If user not found or validation fails
        """
        # Get existing user
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found")

        # Check username uniqueness if changed
        if username and username != user.username:
            existing = self.user_repository.get_by_username(username)
            if existing:
                raise ValueError(f"Username '{username}' already exists")
            user.username = username

        # Check email uniqueness if changed
        if email and email != user.email:
            existing = self.user_repository.get_by_email(email)
            if existing:
                raise ValueError(f"Email '{email}' already exists")
            user.email = email

        # Update other fields if provided
        if password:
            user.password = password
        if role:
            user.role = role
        if is_active is not None:
            user.is_active = is_active

        # Validate updated entity
        user.__post_init__()

        return self.user_repository.update(user)

    def delete_user(self, user_id: int) -> bool:
        """
        Delete user by ID.

        Args:
            user_id: User identifier

        Returns:
            True if deleted, False if not found
        """
        return self.user_repository.delete(user_id)
