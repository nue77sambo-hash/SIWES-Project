
from django.urls import path, include # 'path' defines individual URL patterns, 'include' allows you to include URL patterns defined elsewhere
from rest_framework.routers import DefaultRouter # automatically generates URL patterns for registered ViewSets

from .views import (
    CategoryViewSet,
    BookViewSet,
    SavedBookViewSet,
    BookRequestViewSet,
    AdminBookRequestViewSet,
    BookCopyViewSet,
    RegisterView,
    LoginView,
    LogoutView,
    CurrentUserView
)

"""
ViewSets are registered with your router
authentication views are manually assigned URL patterns
"""

router = DefaultRouter() # API router creation

# registers __ViewSet under the [basename] URL prefix
router.register("categories", CategoryViewSet, basename="categories")
router.register("books", BookViewSet, basename="books")
router.register("saved-books", SavedBookViewSet, basename="saved-books")
router.register("book-requests", BookRequestViewSet, basename="book-requests")
router.register(
    "admin/book-requests",
    AdminBookRequestViewSet,
    basename="admin-book-requests"
)
router.register("admin/book-copies", BookCopyViewSet, basename="book-copies")

"""
GET /api/categories/	Retrieve categories
GET /api/books/	Retrieve books
GET /api/books/3/	Retrieve a particular book
POST /api/books/	Create a book
PATCH /api/books/3/	Partially update a book
DELETE /api/books/3/	Delete a book
GET /api/saved-books/	Retrieve the authenticated user's saved books
POST /api/saved-books/	Save a book
GET /api/book-requests/	Retrieve the authenticated user's requests
POST /api/book-requests/	Submit a reservation request
GET /api/admin/book-requests/	Retrieve requests for administrative management
GET /api/admin/book-copies/	Retrieve physical copies
"""

urlpatterns = [
    path("", include(router.urls)),

    # Authentication
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", CurrentUserView.as_view(), name="current-user"),
]