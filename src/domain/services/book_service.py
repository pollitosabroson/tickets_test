"""
Book domain service.
Contains business logic for book management.
"""

from typing import List, Optional

from domain.entities.book import Book
from domain.ports.book_repository import BookRepository


class BookService:
    """
    Book domain service.

    Encapsulates business logic for book operations.
    """

    def __init__(self, book_repository: BookRepository) -> None:
        """
        Initialize service with repository dependency.

        Args:
            book_repository: Repository implementation for book persistence
        """
        self.book_repository = book_repository

    def create_book(self, title: str, author: str, pages: Optional[List[dict]] = None) -> Book:
        """
        Create a new book.

        Business rules:
        - Title must be unique
        - Book must have valid title and author
        - Pages (if provided) must have valid page_number and content

        Args:
            title: Book title
            author: Book author
            pages: Optional list of pages [{'page_number': 1, 'content': '...'}]

        Returns:
            Created book entity

        Raises:
            ValueError: If title already exists or validation fails
        """
        # Check if title already exists
        existing_book = self.book_repository.get_by_title(title)
        if existing_book:
            raise ValueError(f"Book with title '{title}' already exists")

        # Create book entity (validation happens in __post_init__)
        book = Book(title=title, author=author)

        # Add pages if provided
        if pages:
            for page_data in pages:
                book.add_page(page_number=page_data["page_number"], content=page_data["content"])

        # Persist book
        return self.book_repository.create(book)

    def get_book_by_id(self, book_id: int) -> Optional[Book]:
        """
        Get book by ID.

        Args:
            book_id: Book identifier

        Returns:
            Book entity or None if not found
        """
        return self.book_repository.get_by_id(book_id)

    def list_books(self, author: Optional[str] = None) -> List[Book]:
        """
        List all books, optionally filtered by author.

        Args:
            author: Optional author filter

        Returns:
            List of books
        """
        return self.book_repository.list_all(author=author)

    def update_book(
        self, book_id: int, title: Optional[str] = None, author: Optional[str] = None
    ) -> Book:
        """
        Update book information (not pages).

        Business rules:
        - Book must exist
        - If title changes, new title must be unique

        Args:
            book_id: Book identifier
            title: New title (optional)
            author: New author (optional)

        Returns:
            Updated book entity

        Raises:
            ValueError: If book not found or validation fails
        """
        # Get existing book
        book = self.book_repository.get_by_id(book_id)
        if not book:
            raise ValueError(f"Book with ID {book_id} not found")

        # Check title uniqueness if changed
        if title and title != book.title:
            existing = self.book_repository.get_by_title(title)
            if existing:
                raise ValueError(f"Book with title '{title}' already exists")
            book.title = title

        # Update author if provided
        if author:
            book.author = author

        # Validate updated entity
        book.__post_init__()

        return self.book_repository.update(book)

    def add_page_to_book(self, book_id: int, page_number: int, content: str) -> Book:
        """
        Add a new page to a book.

        Args:
            book_id: Book identifier
            page_number: Page number (must be unique within book)
            content: Page content

        Returns:
            Updated book entity

        Raises:
            ValueError: If book not found or page number already exists
        """
        book = self.book_repository.get_by_id(book_id)
        if not book:
            raise ValueError(f"Book with ID {book_id} not found")

        book.add_page(page_number, content)
        return self.book_repository.update(book)

    def update_page_in_book(self, book_id: int, page_number: int, content: str) -> Book:
        """
        Update content of an existing page.

        Args:
            book_id: Book identifier
            page_number: Page number to update
            content: New content

        Returns:
            Updated book entity

        Raises:
            ValueError: If book or page not found
        """
        book = self.book_repository.get_by_id(book_id)
        if not book:
            raise ValueError(f"Book with ID {book_id} not found")

        book.update_page(page_number, content)
        return self.book_repository.update(book)

    def delete_page_from_book(self, book_id: int, page_number: int) -> Book:
        """
        Remove a page from a book.

        Args:
            book_id: Book identifier
            page_number: Page number to remove

        Returns:
            Updated book entity

        Raises:
            ValueError: If book or page not found
        """
        book = self.book_repository.get_by_id(book_id)
        if not book:
            raise ValueError(f"Book with ID {book_id} not found")

        book.remove_page(page_number)
        return self.book_repository.update(book)

    def delete_book(self, book_id: int) -> bool:
        """
        Delete book by ID.

        Args:
            book_id: Book identifier

        Returns:
            True if deleted, False if not found
        """
        return self.book_repository.delete(book_id)
