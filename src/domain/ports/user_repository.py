"""
User repository port (interface).
Defines the contract for user persistence operations.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from domain.entities.user import User


class UserRepository(ABC):
    """
    Port for User persistence operations.

    This interface must be implemented by adapters in the infrastructure layer.
    """

    @abstractmethod
    def create(self, user: User) -> User:
        """
        Create a new user.

        Args:
            user: User entity to create

        Returns:
            Created user with assigned ID
        """
        pass

    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User identifier

        Returns:
            User entity or None if not found
        """
        pass

    @abstractmethod
    def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.

        Args:
            username: Username to search

        Returns:
            User entity or None if not found
        """
        pass

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.

        Args:
            email: Email to search

        Returns:
            User entity or None if not found
        """
        pass

    @abstractmethod
    def list_all(self) -> List[User]:
        """
        List all users.

        Returns:
            List of all users
        """
        pass

    @abstractmethod
    def update(self, user: User) -> User:
        """
        Update existing user.

        Args:
            user: User entity with updated data

        Returns:
            Updated user entity
        """
        pass

    @abstractmethod
    def delete(self, user_id: int) -> bool:
        """
        Delete user by ID.

        Args:
            user_id: User identifier

        Returns:
            True if deleted, False if not found
        """
        pass
