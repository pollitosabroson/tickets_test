"""
User repository adapter using Django ORM.
Implements the UserRepository port from domain layer.
"""

from typing import List, Optional

from django.contrib.auth.hashers import make_password

from domain.entities.user import User as UserEntity
from domain.entities.user import UserRole
from domain.ports.user_repository import UserRepository as UserRepositoryPort
from infrastructure.persistence.models import User as UserModel


class DjangoUserRepository(UserRepositoryPort):
    """
    Django ORM implementation of UserRepository port.

    Maps between domain entities and Django ORM models.
    """

    def _to_entity(self, model: UserModel) -> UserEntity:
        """
        Convert Django model to domain entity.

        Args:
            model: Django User model instance

        Returns:
            User domain entity
        """
        return UserEntity(
            id=model.id,
            username=model.username,
            email=model.email,
            password=model.password,  # Already hashed
            role=UserRole(model.role),
            is_active=model.is_active,
            created_at=model.date_joined,
            updated_at=model.last_login,
        )

    def _to_model(self, entity: UserEntity, model: Optional[UserModel] = None) -> UserModel:
        """
        Convert domain entity to Django model.

        Args:
            entity: User domain entity
            model: Existing Django model to update (optional)

        Returns:
            Django User model instance
        """
        if model is None:
            model = UserModel()

        model.username = entity.username
        model.email = entity.email
        model.role = entity.role.value
        model.is_active = entity.is_active

        # Hash password if it's a new password (not already hashed)
        if entity.password and not entity.password.startswith("pbkdf2_"):
            model.password = make_password(entity.password)
        else:
            model.password = entity.password

        return model

    def create(self, user: UserEntity) -> UserEntity:
        """Create a new user."""
        model = self._to_model(user)
        model.save()
        return self._to_entity(model)

    def get_by_id(self, user_id: int) -> Optional[UserEntity]:
        """Get user by ID."""
        try:
            model = UserModel.objects.get(id=user_id)
            return self._to_entity(model)
        except UserModel.DoesNotExist:
            return None

    def get_by_username(self, username: str) -> Optional[UserEntity]:
        """Get user by username."""
        try:
            model = UserModel.objects.get(username=username)
            return self._to_entity(model)
        except UserModel.DoesNotExist:
            return None

    def get_by_email(self, email: str) -> Optional[UserEntity]:
        """Get user by email."""
        try:
            model = UserModel.objects.get(email=email)
            return self._to_entity(model)
        except UserModel.DoesNotExist:
            return None

    def list_all(self) -> List[UserEntity]:
        """List all users."""
        models = UserModel.objects.all()
        return [self._to_entity(model) for model in models]

    def update(self, user: UserEntity) -> UserEntity:
        """Update existing user."""
        if not user.id:
            raise ValueError("User ID is required for update")

        try:
            model = UserModel.objects.get(id=user.id)
            model = self._to_model(user, model)
            model.save()
            return self._to_entity(model)
        except UserModel.DoesNotExist:
            raise ValueError(f"User with ID {user.id} not found")

    def delete(self, user_id: int) -> bool:
        """Delete user by ID."""
        try:
            model = UserModel.objects.get(id=user_id)
            model.delete()
            return True
        except UserModel.DoesNotExist:
            return False
