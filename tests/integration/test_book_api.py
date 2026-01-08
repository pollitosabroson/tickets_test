"""
Integration tests for Book API endpoints.
Tests role-based permissions (editors vs readers).
"""

import pytest
from rest_framework.test import APIClient

from infrastructure.persistence.models import Book, Page, User


@pytest.mark.django_db
class TestBookAPIPermissions:
    """Test Book API with different user roles."""

    @pytest.fixture
    def api_client(self):
        """Create API client."""
        return APIClient()

    @pytest.fixture
    def editor_user(self):
        """Create an editor user."""
        return User.objects.create_user(
            username="editor", email="editor@test.com", password="testpass123", role="editor"
        )

    @pytest.fixture
    def reader_user(self):
        """Create a reader user."""
        return User.objects.create_user(
            username="reader", email="reader@test.com", password="testpass123", role="reader"
        )

    @pytest.fixture
    def sample_book(self):
        """Create a sample book with pages."""
        book = Book.objects.create(title="Test Book", author="Test Author")
        Page.objects.create(book=book, page_number=1, content="Page 1 content")
        Page.objects.create(book=book, page_number=2, content="Page 2 content")
        return book

    def test_list_books_requires_authentication(self, api_client):
        """Test that listing books requires authentication."""
        response = api_client.get("/api/v1/books/")
        assert response.status_code == 401

    def test_editor_can_list_books(self, api_client, editor_user, sample_book):
        """Test that editors can list books."""
        api_client.force_authenticate(user=editor_user)
        response = api_client.get("/api/v1/books/")

        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["title"] == "Test Book"

    def test_reader_can_list_books(self, api_client, reader_user, sample_book):
        """Test that readers can list books."""
        api_client.force_authenticate(user=reader_user)
        response = api_client.get("/api/v1/books/")

        assert response.status_code == 200
        assert len(response.data) == 1

    def test_editor_can_retrieve_book(self, api_client, editor_user, sample_book):
        """Test that editors can retrieve a specific book."""
        api_client.force_authenticate(user=editor_user)
        response = api_client.get(f"/api/v1/books/{sample_book.id}/")

        assert response.status_code == 200
        assert response.data["title"] == "Test Book"
        assert len(response.data["pages"]) == 2

    def test_reader_can_retrieve_book(self, api_client, reader_user, sample_book):
        """Test that readers can retrieve a specific book."""
        api_client.force_authenticate(user=reader_user)
        response = api_client.get(f"/api/v1/books/{sample_book.id}/")

        assert response.status_code == 200
        assert response.data["title"] == "Test Book"

    def test_editor_can_create_book(self, api_client, editor_user):
        """Test that editors can create books."""
        api_client.force_authenticate(user=editor_user)
        response = api_client.post(
            "/api/v1/books/",
            {
                "title": "New Book",
                "author": "New Author",
                "pages": [
                    {"page_number": 1, "content": "First page"},
                    {"page_number": 2, "content": "Second page"},
                ],
            },
            format="json",
        )

        assert response.status_code == 201
        assert response.data["title"] == "New Book"
        assert response.data["total_pages"] == 2
        assert Book.objects.filter(title="New Book").exists()

    def test_reader_cannot_create_book(self, api_client, reader_user):
        """Test that readers cannot create books."""
        api_client.force_authenticate(user=reader_user)
        response = api_client.post(
            "/api/v1/books/", {"title": "New Book", "author": "New Author"}, format="json"
        )

        assert response.status_code == 403

    def test_unauthenticated_cannot_create_book(self, api_client):
        """Test that unauthenticated users cannot create books."""
        response = api_client.post(
            "/api/v1/books/", {"title": "New Book", "author": "New Author"}, format="json"
        )

        assert response.status_code == 401

    def test_editor_can_update_book(self, api_client, editor_user, sample_book):
        """Test that editors can update books."""
        api_client.force_authenticate(user=editor_user)
        response = api_client.patch(
            f"/api/v1/books/{sample_book.id}/", {"title": "Updated Title"}, format="json"
        )

        assert response.status_code == 200
        assert response.data["title"] == "Updated Title"

        sample_book.refresh_from_db()
        assert sample_book.title == "Updated Title"

    def test_reader_cannot_update_book(self, api_client, reader_user, sample_book):
        """Test that readers cannot update books."""
        api_client.force_authenticate(user=reader_user)
        response = api_client.patch(
            f"/api/v1/books/{sample_book.id}/", {"title": "Updated Title"}, format="json"
        )

        assert response.status_code == 403

    def test_editor_can_delete_book(self, api_client, editor_user, sample_book):
        """Test that editors can delete books."""
        book_id = sample_book.id
        api_client.force_authenticate(user=editor_user)
        response = api_client.delete(f"/api/v1/books/{book_id}/")

        assert response.status_code == 204
        assert not Book.objects.filter(id=book_id).exists()

    def test_reader_cannot_delete_book(self, api_client, reader_user, sample_book):
        """Test that readers cannot delete books."""
        api_client.force_authenticate(user=reader_user)
        response = api_client.delete(f"/api/v1/books/{sample_book.id}/")

        assert response.status_code == 403

    def test_editor_can_add_page_to_book(self, api_client, editor_user, sample_book):
        """Test that editors can add pages to books."""
        api_client.force_authenticate(user=editor_user)
        response = api_client.post(
            f"/api/v1/books/{sample_book.id}/pages/",
            {"page_number": 3, "content": "Third page content"},
            format="json",
        )

        assert response.status_code == 200
        assert response.data["total_pages"] == 3
        assert Page.objects.filter(book=sample_book, page_number=3).exists()

    def test_reader_cannot_add_page_to_book(self, api_client, reader_user, sample_book):
        """Test that readers cannot add pages to books."""
        api_client.force_authenticate(user=reader_user)
        response = api_client.post(
            f"/api/v1/books/{sample_book.id}/pages/",
            {"page_number": 3, "content": "Third page content"},
            format="json",
        )

        assert response.status_code == 403

    def test_create_book_with_duplicate_title_fails(self, api_client, editor_user, sample_book):
        """Test that creating a book with duplicate title fails."""
        api_client.force_authenticate(user=editor_user)
        response = api_client.post(
            "/api/v1/books/",
            {"title": "Test Book", "author": "Another Author"},  # Same as sample_book
            format="json",
        )

        assert response.status_code == 400
        assert "error" in response.data

    def test_filter_books_by_author(self, api_client, editor_user):
        """Test filtering books by author."""
        Book.objects.create(title="Book 1", author="Author A")
        Book.objects.create(title="Book 2", author="Author B")
        Book.objects.create(title="Book 3", author="Author A")

        api_client.force_authenticate(user=editor_user)
        response = api_client.get("/api/v1/books/?author=Author A")

        assert response.status_code == 200
        assert len(response.data) == 2

    def test_delete_book_cascades_to_pages(self, api_client, editor_user, sample_book):
        """Test that deleting a book also deletes its pages."""
        book_id = sample_book.id
        page_count = Page.objects.filter(book=sample_book).count()
        assert page_count == 2

        api_client.force_authenticate(user=editor_user)
        response = api_client.delete(f"/api/v1/books/{book_id}/")

        assert response.status_code == 204
        assert Page.objects.filter(book_id=book_id).count() == 0
