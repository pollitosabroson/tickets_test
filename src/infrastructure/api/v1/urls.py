"""
API v1 URL Configuration.
"""

from django.urls import path
from rest_framework.routers import DefaultRouter

from .auth_views import LoginView, TokenRefreshView, TokenVerifyView
from .book_views import BookViewSet
from .views import UserViewSet

router = DefaultRouter()

# Register ViewSets
router.register(r"users", UserViewSet, basename="user")
router.register(r"books", BookViewSet, basename="book")

# Authentication endpoints
auth_urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/verify/", TokenVerifyView.as_view(), name="token_verify"),
]

urlpatterns = router.urls + auth_urlpatterns
