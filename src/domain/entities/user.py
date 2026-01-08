"""
User domain entity.
Pure business logic - no framework dependencies.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class UserRole(str, Enum):
    """User roles in the system."""

    EDITOR = "editor"
    READER = "reader"


@dataclass
class User:
    """
    User domain entity.

    Represents a user in the books catalog system.
    """

    username: str
    email: str
    password: str
    role: UserRole
    id: Optional[int] = None
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        """Validate entity after initialization."""
        if not self.username or len(self.username.strip()) == 0:
            raise ValueError("Username cannot be empty")

        if not self.email or "@" not in self.email:
            raise ValueError("Invalid email format")

        if not self.password or len(self.password) < 8:
            raise ValueError("Password must be at least 8 characters")

    def is_editor(self) -> bool:
        """Check if user has editor role."""
        return self.role == UserRole.EDITOR

    def is_reader(self) -> bool:
        """Check if user has reader role."""
        return self.role == UserRole.READER
