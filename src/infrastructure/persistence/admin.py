"""
Django Admin configuration for persistence models.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for custom User model."""

    list_display = ["username", "email", "role", "is_active", "is_staff", "date_joined"]
    list_filter = ["role", "is_active", "is_staff", "date_joined"]
    search_fields = ["username", "email"]

    fieldsets = BaseUserAdmin.fieldsets + (("Role Information", {"fields": ("role",)}),)

    add_fieldsets = BaseUserAdmin.add_fieldsets + (("Role Information", {"fields": ("role",)}),)
