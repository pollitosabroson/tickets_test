"""
Book and Page domain entities.
Pure business logic - no framework dependencies.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class Page:
    """
    Page entity representing a single page of a book.
    """

    page_number: int
    content: str
    id: Optional[int] = None

    def __post_init__(self) -> None:
        """Validate page after initialization."""
        if self.page_number < 1:
            raise ValueError("Page number must be greater than 0")

        if not self.content or len(self.content.strip()) == 0:
            raise ValueError("Page content cannot be empty")


@dataclass
class Book:
    """
    Book domain entity.

    Represents a book in the catalog system.
    """

    title: str
    author: str
    pages: List[Page] = field(default_factory=list)
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        """Validate book after initialization."""
        if not self.title or len(self.title.strip()) == 0:
            raise ValueError("Book title cannot be empty")

        if not self.author or len(self.author.strip()) == 0:
            raise ValueError("Book author cannot be empty")

    def add_page(self, page_number: int, content: str) -> None:
        """
        Add a new page to the book.

        Args:
            page_number: Page number (must be unique within book)
            content: Page content

        Raises:
            ValueError: If page number already exists
        """
        # Check if page number already exists
        if any(p.page_number == page_number for p in self.pages):
            raise ValueError(f"Page number {page_number} already exists")

        page = Page(page_number=page_number, content=content)
        self.pages.append(page)
        self.pages.sort(key=lambda p: p.page_number)

    def update_page(self, page_number: int, content: str) -> None:
        """
        Update content of an existing page.

        Args:
            page_number: Page number to update
            content: New content

        Raises:
            ValueError: If page number doesn't exist
        """
        for page in self.pages:
            if page.page_number == page_number:
                if not content or len(content.strip()) == 0:
                    raise ValueError("Page content cannot be empty")
                page.content = content
                return

        raise ValueError(f"Page number {page_number} not found")

    def remove_page(self, page_number: int) -> None:
        """
        Remove a page from the book.

        Args:
            page_number: Page number to remove

        Raises:
            ValueError: If page number doesn't exist
        """
        for i, page in enumerate(self.pages):
            if page.page_number == page_number:
                self.pages.pop(i)
                return

        raise ValueError(f"Page number {page_number} not found")

    def get_page(self, page_number: int) -> Optional[Page]:
        """
        Get a specific page by number.

        Args:
            page_number: Page number to retrieve

        Returns:
            Page if found, None otherwise
        """
        for page in self.pages:
            if page.page_number == page_number:
                return page
        return None

    def total_pages(self) -> int:
        """Get total number of pages."""
        return len(self.pages)
