"""
Book repository adapter using Django ORM.
Implements the BookRepository port from domain layer.
"""

from typing import List, Optional

from domain.entities.book import Book as BookEntity
from domain.entities.book import Page as PageEntity
from domain.ports.book_repository import BookRepository as BookRepositoryPort
from infrastructure.persistence.models import Book as BookModel
from infrastructure.persistence.models import Page as PageModel


class DjangoBookRepository(BookRepositoryPort):
    """
    Django ORM implementation of BookRepository port.

    Maps between domain entities and Django ORM models.
    """

    def _to_entity(self, model: BookModel) -> BookEntity:
        """
        Convert Django model to domain entity including pages.

        Args:
            model: Django Book model instance

        Returns:
            Book domain entity with pages
        """
        pages = [
            PageEntity(id=page.id, page_number=page.page_number, content=page.content)
            for page in model.pages.all().order_by("page_number")
        ]

        return BookEntity(
            id=model.id,
            title=model.title,
            author=model.author,
            pages=pages,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _to_model(self, entity: BookEntity, model: Optional[BookModel] = None) -> BookModel:
        """
        Convert domain entity to Django model.

        Args:
            entity: Book domain entity
            model: Existing Django model to update (optional)

        Returns:
            Django Book model instance
        """
        if model is None:
            model = BookModel()

        model.title = entity.title
        model.author = entity.author

        return model

    def create(self, book: BookEntity) -> BookEntity:
        """Create a new book with its pages."""
        model = self._to_model(book)
        model.save()

        # Create pages
        for page in book.pages:
            PageModel.objects.create(book=model, page_number=page.page_number, content=page.content)

        return self._to_entity(model)

    def get_by_id(self, book_id: int) -> Optional[BookEntity]:
        """Get book by ID including all pages."""
        try:
            model = BookModel.objects.prefetch_related("pages").get(id=book_id)
            return self._to_entity(model)
        except BookModel.DoesNotExist:
            return None

    def get_by_title(self, title: str) -> Optional[BookEntity]:
        """Get book by title."""
        try:
            model = BookModel.objects.prefetch_related("pages").get(title=title)
            return self._to_entity(model)
        except BookModel.DoesNotExist:
            return None

    def list_all(self, author: Optional[str] = None) -> List[BookEntity]:
        """List all books, optionally filtered by author."""
        queryset = BookModel.objects.prefetch_related("pages")

        if author:
            queryset = queryset.filter(author__icontains=author)

        return [self._to_entity(model) for model in queryset.all()]

    def update(self, book: BookEntity) -> BookEntity:
        """Update existing book and its pages."""
        if not book.id:
            raise ValueError("Book ID is required for update")

        try:
            model = BookModel.objects.get(id=book.id)
            model = self._to_model(book, model)
            model.save()

            # Delete existing pages and recreate
            model.pages.all().delete()
            for page in book.pages:
                PageModel.objects.create(
                    book=model, page_number=page.page_number, content=page.content
                )

            return self._to_entity(model)
        except BookModel.DoesNotExist:
            raise ValueError(f"Book with ID {book.id} not found")

    def delete(self, book_id: int) -> bool:
        """Delete book by ID (cascades to pages)."""
        try:
            model = BookModel.objects.get(id=book_id)
            model.delete()
            return True
        except BookModel.DoesNotExist:
            return False
