"""
DRF ViewSets for Book API.
"""

from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from domain.services.book_service import BookService
from infrastructure.adapters.repositories.book_repository import DjangoBookRepository

from .book_serializers import (
    BookCreateSerializer,
    BookSerializer,
    BookUpdateSerializer,
    PageCreateUpdateSerializer,
)


class IsEditorOrReadOnly(BasePermission):
    """
    Custom permission: editors can create/update/delete, readers can only read.
    """

    def has_permission(self, request, view):
        # Allow read operations for everyone (authenticated)
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return request.user and request.user.is_authenticated

        # Write operations only for editors
        return request.user and request.user.is_authenticated and request.user.role == "editor"


@extend_schema_view(
    list=extend_schema(
        summary="List all books",
        description="Retrieve a list of all books in the catalog. Optionally filter by author.",
        parameters=[
            OpenApiParameter(
                name="author", description="Filter books by author name", required=False, type=str
            )
        ],
        tags=["Books"],
    ),
    retrieve=extend_schema(
        summary="Get book by ID",
        description="Retrieve detailed information about a specific book including all pages",
        tags=["Books"],
    ),
    create=extend_schema(
        summary="Create new book (Editors only)",
        description="Create a new book with optional pages. Requires editor role.",
        request=BookCreateSerializer,
        responses={201: BookSerializer},
        tags=["Books"],
    ),
    update=extend_schema(
        summary="Update book (Editors only)",
        description="Update book title and/or author. Requires editor role.",
        request=BookUpdateSerializer,
        responses={200: BookSerializer},
        tags=["Books"],
    ),
    partial_update=extend_schema(
        summary="Partially update book (Editors only)",
        description="Update specific fields of a book. Requires editor role.",
        request=BookUpdateSerializer,
        responses={200: BookSerializer},
        tags=["Books"],
    ),
    destroy=extend_schema(
        summary="Delete book (Editors only)",
        description="Delete a book and all its pages. Requires editor role.",
        tags=["Books"],
    ),
)
class BookViewSet(viewsets.ViewSet):
    """
    ViewSet for Book CRUD operations.

    Permissions:
    - Readers: Can list and retrieve books
    - Editors: Can create, update, and delete books
    """

    permission_classes = [IsEditorOrReadOnly]

    def __init__(self, **kwargs):
        """Initialize ViewSet with domain service."""
        super().__init__(**kwargs)
        self.book_repository = DjangoBookRepository()
        self.book_service = BookService(self.book_repository)

    def list(self, request):
        """List all books, optionally filtered by author."""
        author = request.query_params.get("author", None)
        books = self.book_service.list_books(author=author)

        # Convert domain entities to serializable data
        books_data = [
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "pages": [{"page_number": p.page_number, "content": p.content} for p in book.pages],
                "total_pages": book.total_pages(),
                "created_at": book.created_at,
                "updated_at": book.updated_at,
            }
            for book in books
        ]

        serializer = BookSerializer(books_data, many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        """Get book by ID."""
        try:
            book = self.book_service.get_book_by_id(int(pk))
            if not book:
                return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)

            book_data = {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "pages": [{"page_number": p.page_number, "content": p.content} for p in book.pages],
                "total_pages": book.total_pages(),
                "created_at": book.created_at,
                "updated_at": book.updated_at,
            }

            serializer = BookSerializer(book_data)
            return Response(serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def create(self, request):
        """Create new book."""
        serializer = BookCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            pages_data = serializer.validated_data.pop("pages", [])

            book = self.book_service.create_book(
                title=serializer.validated_data["title"],
                author=serializer.validated_data["author"],
                pages=pages_data,
            )

            book_data = {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "pages": [{"page_number": p.page_number, "content": p.content} for p in book.pages],
                "total_pages": book.total_pages(),
                "created_at": book.created_at,
                "updated_at": book.updated_at,
            }

            response_serializer = BookSerializer(book_data)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, pk=None):
        """Update book (full update)."""
        return self.partial_update(request, pk)

    def partial_update(self, request, pk=None):
        """Partial update book."""
        serializer = BookUpdateSerializer(data=request.data, partial=True)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            book = self.book_service.update_book(
                book_id=int(pk),
                title=serializer.validated_data.get("title"),
                author=serializer.validated_data.get("author"),
            )

            book_data = {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "pages": [{"page_number": p.page_number, "content": p.content} for p in book.pages],
                "total_pages": book.total_pages(),
                "created_at": book.created_at,
                "updated_at": book.updated_at,
            }

            response_serializer = BookSerializer(book_data)
            return Response(response_serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, pk=None):
        """Delete book."""
        try:
            deleted = self.book_service.delete_book(int(pk))
            if deleted:
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                return Response({"error": "Book not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        summary="Add page to book (Editors only)",
        description="Add a new page to an existing book",
        request=PageCreateUpdateSerializer,
        responses={200: BookSerializer},
        tags=["Books"],
    )
    @action(detail=True, methods=["post"], url_path="pages")
    def add_page(self, request, pk=None):
        """Add a page to a book."""
        serializer = PageCreateUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            book = self.book_service.add_page_to_book(
                book_id=int(pk),
                page_number=serializer.validated_data["page_number"],
                content=serializer.validated_data["content"],
            )

            book_data = {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "pages": [{"page_number": p.page_number, "content": p.content} for p in book.pages],
                "total_pages": book.total_pages(),
                "created_at": book.created_at,
                "updated_at": book.updated_at,
            }

            response_serializer = BookSerializer(book_data)
            return Response(response_serializer.data)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
