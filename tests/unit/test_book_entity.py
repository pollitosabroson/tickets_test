"""
Unit tests for Book and Page domain entities.
"""

import pytest

from domain.entities.book import Book, Page


class TestPageEntity:
    """Test Page entity."""

    def test_create_valid_page(self):
        """Test creating a valid page."""
        page = Page(page_number=1, content="Test content")

        assert page.page_number == 1
        assert page.content == "Test content"
        assert page.id is None

    def test_page_number_less_than_one_raises_error(self):
        """Test that page number < 1 raises error."""
        with pytest.raises(ValueError, match="Page number must be greater than 0"):
            Page(page_number=0, content="Test")

    def test_empty_content_raises_error(self):
        """Test that empty content raises error."""
        with pytest.raises(ValueError, match="Page content cannot be empty"):
            Page(page_number=1, content="")

    def test_whitespace_content_raises_error(self):
        """Test that whitespace-only content raises error."""
        with pytest.raises(ValueError, match="Page content cannot be empty"):
            Page(page_number=1, content="   ")


class TestBookEntity:
    """Test Book entity."""

    def test_create_valid_book(self):
        """Test creating a valid book."""
        book = Book(title="Test Book", author="Test Author")

        assert book.title == "Test Book"
        assert book.author == "Test Author"
        assert book.pages == []
        assert book.id is None
        assert book.total_pages() == 0

    def test_empty_title_raises_error(self):
        """Test that empty title raises error."""
        with pytest.raises(ValueError, match="Book title cannot be empty"):
            Book(title="", author="Test Author")

    def test_empty_author_raises_error(self):
        """Test that empty author raises error."""
        with pytest.raises(ValueError, match="Book author cannot be empty"):
            Book(title="Test Book", author="")

    def test_add_page_to_book(self):
        """Test adding a page to a book."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(1, "First page content")

        assert book.total_pages() == 1
        assert book.pages[0].page_number == 1
        assert book.pages[0].content == "First page content"

    def test_add_multiple_pages_sorted(self):
        """Test adding multiple pages and they are sorted by page number."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(3, "Third page")
        book.add_page(1, "First page")
        book.add_page(2, "Second page")

        assert book.total_pages() == 3
        assert book.pages[0].page_number == 1
        assert book.pages[1].page_number == 2
        assert book.pages[2].page_number == 3

    def test_add_duplicate_page_number_raises_error(self):
        """Test that adding duplicate page number raises error."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(1, "First page")

        with pytest.raises(ValueError, match="Page number 1 already exists"):
            book.add_page(1, "Duplicate page")

    def test_update_page_content(self):
        """Test updating page content."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(1, "Original content")
        book.update_page(1, "Updated content")

        assert book.pages[0].content == "Updated content"

    def test_update_nonexistent_page_raises_error(self):
        """Test updating non-existent page raises error."""
        book = Book(title="Test Book", author="Test Author")

        with pytest.raises(ValueError, match="Page number 1 not found"):
            book.update_page(1, "New content")

    def test_update_page_with_empty_content_raises_error(self):
        """Test updating page with empty content raises error."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(1, "Original content")

        with pytest.raises(ValueError, match="Page content cannot be empty"):
            book.update_page(1, "")

    def test_remove_page(self):
        """Test removing a page from book."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(1, "First page")
        book.add_page(2, "Second page")

        book.remove_page(1)

        assert book.total_pages() == 1
        assert book.pages[0].page_number == 2

    def test_remove_nonexistent_page_raises_error(self):
        """Test removing non-existent page raises error."""
        book = Book(title="Test Book", author="Test Author")

        with pytest.raises(ValueError, match="Page number 1 not found"):
            book.remove_page(1)

    def test_get_page(self):
        """Test getting a specific page."""
        book = Book(title="Test Book", author="Test Author")
        book.add_page(1, "First page")
        book.add_page(2, "Second page")

        page = book.get_page(2)

        assert page is not None
        assert page.page_number == 2
        assert page.content == "Second page"

    def test_get_nonexistent_page_returns_none(self):
        """Test getting non-existent page returns None."""
        book = Book(title="Test Book", author="Test Author")

        page = book.get_page(1)

        assert page is None
