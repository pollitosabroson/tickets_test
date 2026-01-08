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


class Book(models.Model):
    """
    Book model for the catalog.
    """

    title = models.CharField(max_length=255, unique=True, help_text="Book title (must be unique)")
    author = models.CharField(max_length=255, help_text="Book author")
    created_at = models.DateTimeField(auto_now_add=True, help_text="Date when book was created")
    updated_at = models.DateTimeField(auto_now=True, help_text="Date when book was last updated")

    class Meta:
        db_table = "books"
        verbose_name = "Book"
        verbose_name_plural = "Books"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["author"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} by {self.author}"


class Page(models.Model):
    """
    Page model representing a single page of a book.
    """

    book = models.ForeignKey(
        Book, on_delete=models.CASCADE, related_name="pages", help_text="Book this page belongs to"
    )
    page_number = models.PositiveIntegerField(help_text="Page number (starting from 1)")
    content = models.TextField(help_text="Content of the page")

    class Meta:
        db_table = "pages"
        verbose_name = "Page"
        verbose_name_plural = "Pages"
        ordering = ["page_number"]
        unique_together = [["book", "page_number"]]
        indexes = [
            models.Index(fields=["book", "page_number"]),
        ]

    def __str__(self) -> str:
        return f"Page {self.page_number} of {self.book.title}"
        return f"{self.username} ({self.role})"
