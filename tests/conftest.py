"""
Pytest configuration and shared fixtures.
"""

import pytest
from django.contrib.auth.models import User


@pytest.fixture
def api_client():
    """DRF API Client fixture."""
    from rest_framework.test import APIClient

    return APIClient()


@pytest.fixture
def editor_user(db):
    """Create an editor user fixture."""
    user = User.objects.create_user(
        username="editor_test", email="editor@test.com", password="testpass123"
    )
    # Add editor permissions here when we implement permissions
    return user


@pytest.fixture
def reader_user(db):
    """Create a reader user fixture."""
    user = User.objects.create_user(
        username="reader_test", email="reader@test.com", password="testpass123"
    )
    # Add reader permissions here when we implement permissions
    return user
