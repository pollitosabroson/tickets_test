"""
Book repository port (interface).
Defines the contract for book persistence operations.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from domain.entities.book import Book


class BookRepository(ABC):
    """
    Port for Book persistence operations.

    This interface must be implemented by adapters in the infrastructure layer.
    """

    @abstractmethod
    def create(self, book: Book) -> Book:
        """
        Create a new book with its pages.

        Args:
            book: Book entity to create

        Returns:
            Created book with assigned ID
        """
        pass

    @abstractmethod
    def get_by_id(self, book_id: int) -> Optional[Book]:
        """
        Get book by ID including all pages.

        Args:
            book_id: Book identifier

        Returns:
            Book entity or None if not found
        """
        pass

    @abstractmethod
    def get_by_title(self, title: str) -> Optional[Book]:
        """
        Get book by title.

        Args:
            title: Book title

        Returns:
            Book entity or None if not found
        """
        pass

    @abstractmethod
    def list_all(self, author: Optional[str] = None) -> List[Book]:
        """
        List all books, optionally filtered by author.

        Args:
            author: Optional author filter

        Returns:
            List of books
        """
        pass

    @abstractmethod
    def update(self, book: Book) -> Book:
        """
        Update existing book and its pages.

        Args:
            book: Book entity with updated data

        Returns:
            Updated book entity
        """
        pass

    @abstractmethod
    def delete(self, book_id: int) -> bool:
        """
        Delete book by ID (cascades to pages).

        Args:
            book_id: Book identifier

        Returns:
            True if deleted, False if not found
        """
        pass
