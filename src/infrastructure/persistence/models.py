"""
Django ORM Models (Persistence Layer).
These are the adapters for data persistence.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model extending Django's AbstractUser.

    Adds role field for EDITOR/READER distinction.
    """

    ROLE_CHOICES = [
        ("editor", "Editor"),
        ("reader", "Reader"),
    ]

    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default="reader",
        help_text="User role: editor can create/update, reader can only view",
    )

    class Meta:
        db_table = "users"
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"
