"""
Django Admin configuration for persistence models.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Book, Page, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for custom User model."""

    list_display = ["username", "email", "role", "is_active", "is_staff", "date_joined"]
    list_filter = ["role", "is_active", "is_staff", "date_joined"]
    search_fields = ["username", "email"]

    fieldsets = BaseUserAdmin.fieldsets + (("Role Information", {"fields": ("role",)}),)

    add_fieldsets = BaseUserAdmin.add_fieldsets + (("Role Information", {"fields": ("role",)}),)


class PageInline(admin.TabularInline):
    """Inline admin for pages within book admin."""

    model = Page
    extra = 1
    fields = ["page_number", "content"]
    ordering = ["page_number"]


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    """Admin configuration for Book model."""

    list_display = ["title", "author", "total_pages", "created_at", "updated_at"]
    list_filter = ["author", "created_at"]
    search_fields = ["title", "author"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [PageInline]

    @admin.display(description="Pages")
    def total_pages(self, obj):
        """Display total number of pages."""
        return obj.pages.count()


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    """Admin configuration for Page model."""

    list_display = ["book", "page_number", "content_preview"]
    list_filter = ["book"]
    search_fields = ["book__title", "content"]
    ordering = ["book", "page_number"]

    @admin.display(description="Content Preview")
    def content_preview(self, obj):
        """Show first 50 characters of content."""
        return obj.content[:50] + "..." if len(obj.content) > 50 else obj.content
