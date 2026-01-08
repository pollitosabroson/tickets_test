"""
DRF Serializers for Book API.
"""

from rest_framework import serializers

from infrastructure.persistence.models import Book


class PageSerializer(serializers.Serializer):
    """Serializer for book pages."""

    page_number = serializers.IntegerField(min_value=1, help_text="Page number (starting from 1)")
    content = serializers.CharField(help_text="Content of the page")


class BookSerializer(serializers.Serializer):
    """Serializer for Book model (read operations)."""

    id = serializers.IntegerField(read_only=True)
    title = serializers.CharField()
    author = serializers.CharField()
    pages = PageSerializer(many=True, read_only=True)
    total_pages = serializers.IntegerField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class BookCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating books."""

    pages = PageSerializer(many=True, required=False, help_text="Optional list of pages")

    class Meta:
        model = Book
        fields = ["title", "author", "pages"]

    def validate_title(self, value):
        """Validate title is not empty."""
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError("Title cannot be empty")
        return value

    def validate_author(self, value):
        """Validate author is not empty."""
        if not value or len(value.strip()) == 0:
            raise serializers.ValidationError("Author cannot be empty")
        return value

    def validate_pages(self, value):
        """Validate pages have unique page numbers."""
        if value:
            page_numbers = [p["page_number"] for p in value]
            if len(page_numbers) != len(set(page_numbers)):
                raise serializers.ValidationError("Page numbers must be unique")
        return value


class BookUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating books."""

    title = serializers.CharField(required=False)
    author = serializers.CharField(required=False)

    class Meta:
        model = Book
        fields = ["title", "author"]


class PageCreateUpdateSerializer(serializers.Serializer):
    """Serializer for creating/updating a single page."""

    page_number = serializers.IntegerField(min_value=1, help_text="Page number (starting from 1)")
    content = serializers.CharField(min_length=1, help_text="Content of the page")
