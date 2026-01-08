"""
API v1 URL Configuration.
"""

from rest_framework.routers import DefaultRouter

from .views import UserViewSet

router = DefaultRouter()

# Register ViewSets
router.register(r"users", UserViewSet, basename="user")

urlpatterns = router.urls
