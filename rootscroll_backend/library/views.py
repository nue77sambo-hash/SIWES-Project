from django.shortcuts import render
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework import viewsets # provides classes for building viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.decorators import action # allows me to define custom ViewSet endpoints
from rest_framework.response import Response # creates http responses containing API data

from .models import Category, Book
from .serializers import CategorySerializer, BookSerializer
from .permissions import IsAdminOrReadOnly
from django.db import models
from rest_framework import viewsets
from .models import SavedBook
from .serializers import SavedBookSerializer
from django.db import transaction # allows me to group database operations into a transaction
from django.shortcuts import get_object_or_404 # retreives a record or raises a 404 error if it doesn't exist

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from .models import BookRequest, BookCopy
from .serializers import BookRequestSerializer

from .serializers import BookCopySerializer

from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import AllowAny

from .serializers import (
    UserRegistrationSerializer,
    UserSerializer
)

from django.contrib.auth import authenticate, get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.authentication import TokenAuthentication

# Create your views here.

# Manages library categories
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all() # tells the ViewSet which Category records it should work with
    serializer_class = CategorySerializer # tells the ViewSet which serializer to use when converting category records to & form API rep...
    permission_classes = [IsAdminOrReadOnly] # applies my custom permission class

# Main catalogue API
class BookViewSet(viewsets.ModelViewSet):
    # optimising database queries
    queryset = Book.objects.select_related(
        "category"
    ).prefetch_related(
        "tags",
        "copies"
    )

    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]

    #filtering books
    def get_queryset(self):
        queryset = super().get_queryset()

        # retreiving query parameters
        search = self.request.query_params.get("search")
        category = self.request.query_params.get("category")
        tag = self.request.query_params.get("tag")
        available = self.request.query_params.get("available")

        if search:
            queryset = queryset.filter(
                models.Q(title__icontains=search) |
                models.Q(author__icontains=search) |
                models.Q(description__icontains=search)
            ) # searches across three fields: Title, Author, Description

        if category:
            queryset = queryset.filter(category_id=category)

        if tag:
            queryset = queryset.filter(tags__name__iexact=tag)

        if available == "true":
            queryset = queryset.filter(
                copies__status="available"
            ).distinct()

        return queryset

    @action( # creates a custom API action
        detail=False,
        methods=["get"],
        permission_classes=[AllowAny]
    )
    def available(self, request):
        books = self.get_queryset().filter(
            copies__status="available"
        ).distinct()

        serializer = self.get_serializer(books, many=True)
        return Response(serializer.data)
    # this method retreives books that have available copies, serialises them and returns the result

class SavedBookViewSet(viewsets.ModelViewSet):
    serializer_class = SavedBookSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return SavedBook.objects.filter(
            user=self.request.user
        ).select_related(
            "book",
            "book__category"
        ).prefetch_related(
            "book__tags",
            "book__copies"
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BookRequestViewSet(viewsets.ModelViewSet):
    serializer_class = BookRequestSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    # retreiving requests
    def get_queryset(self):
        return BookRequest.objects.filter(
            user=self.request.user
        ).select_related(
            "book",
            "book__category",
            "assigned_copy"
        )

    # creating a reservation request
    def perform_create(self, serializer):
        book = serializer.validated_data["book"]

        active_request = BookRequest.objects.filter(
            user=self.request.user,
            book=book,
            status__in=[
                BookRequest.RequestStatus.PENDING,
                BookRequest.RequestStatus.APPROVED,
            ]
        ).exists() # checking if there's an active request for the same book

        if active_request:
            raise ValidationError({
                "detail": "You already have an active request for this book."
            })

        if not BookCopy.objects.filter(
            book=book,
            status=BookCopy.CopyStatus.AVAILABLE
        ).exists(): # checking if atleast one available physical copy exists
            raise ValidationError({
                "detail": "This book is currently unavailable."
            })

        serializer.save(user=self.request.user)

    # cancelling a reservation
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        book_request = self.get_object()

        if book_request.status != BookRequest.RequestStatus.PENDING:
            raise ValidationError(
                {"detail": "Only pending requests can be cancelled."}
            )

        book_request.status = BookRequest.RequestStatus.CANCELLED
        book_request.save(update_fields=["status", "updated_at"])

        return Response({
            "message": "Reservation request cancelled successfully."
        }) # if the request is already approved, rejected or completed, the operation is rejected

class AdminBookRequestViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BookRequest.objects.select_related(
        "user",
        "book",
        "assigned_copy"
    ).all()

    serializer_class = BookRequestSerializer
    permission_classes = [IsAdminUser]

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):

        with transaction.atomic():

            book_request = get_object_or_404(
                BookRequest.objects.select_for_update(),
                pk=pk
            )

            if book_request.status != BookRequest.RequestStatus.PENDING:
                raise ValidationError(
                    {"detail": "This request is no longer pending."}
                )

            # Lock the book row to prevent simultaneous approvals
            # for copies belonging to the same book.
            from .models import Book
            Book.objects.select_for_update().get(
                pk=book_request.book_id
            )

            available_copy = BookCopy.objects.select_for_update().filter(
                book=book_request.book,
                status=BookCopy.CopyStatus.AVAILABLE
            ).first()

            if not available_copy:
                raise ValidationError(
                    {"detail": "No physical copies are currently available."}
                )

            available_copy.status = BookCopy.CopyStatus.RESERVED
            available_copy.save(update_fields=["status"])

            book_request.assigned_copy = available_copy
            book_request.status = BookRequest.RequestStatus.APPROVED
            book_request.save(
                update_fields=[
                    "assigned_copy",
                    "status",
                    "updated_at"
                ]
            )

        return Response({
            "message": "Reservation approved successfully.",
            "request_id": book_request.id,
            "copy_code": available_copy.copy_code
        })

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):

        book_request = self.get_object()

        if book_request.status != BookRequest.RequestStatus.PENDING:
            raise ValidationError(
                {"detail": "Only pending requests can be rejected."}
            )

        book_request.status = BookRequest.RequestStatus.REJECTED
        book_request.save(update_fields=["status", "updated_at"])

        return Response({
            "message": "Reservation rejected successfully."
        })

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):

        with transaction.atomic():

            book_request = get_object_or_404(
                BookRequest.objects.select_for_update(),
                pk=pk
            )

            if book_request.status != BookRequest.RequestStatus.APPROVED:
                raise ValidationError(
                    {"detail": "Only approved requests can be completed."}
                )

            copy = BookCopy.objects.select_for_update().get(
                pk=book_request.assigned_copy_id
            )

            if copy.status != BookCopy.CopyStatus.RESERVED:
                raise ValidationError(
                    {"detail": "The assigned copy is not reserved."}
                )

            copy.status = BookCopy.CopyStatus.BORROWED
            copy.save(update_fields=["status"])

            book_request.status = BookRequest.RequestStatus.COMPLETED
            book_request.save(update_fields=["status", "updated_at"])

        return Response({
            "message": "Reservation marked as completed."
        })

# manages individual physical copies
class BookCopyViewSet(viewsets.ModelViewSet):
    queryset = BookCopy.objects.select_related("book").all()
    serializer_class = BookCopySerializer
    permission_classes = [IsAdminUser]

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request): # registration request
        serializer = UserRegistrationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        token, created = Token.objects.get_or_create(
            user=user
        )

        return Response(
            {
                "message": "Account created successfully.",
                "token": token.key,
                "user": UserSerializer(user).data
            },
            status=status.HTTP_201_CREATED
        )

class LoginView(APIView):
    permission_classes = [AllowAny]

    # retreiving submitted credentials
    def post(self, request):
        identifier = request.data.get("identifier", "").strip()
        password = request.data.get("password", "")

        if not identifier or not password:
            return Response(
                {
                    "detail": "Username/email and password are required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        User = get_user_model()

        # Allow login with either username or email.
        try:
            user = User.objects.get(
                email__iexact=identifier
            )
            username = user.username

        except User.DoesNotExist:
            username = identifier

        # authenticating the user
        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:
            return Response(
                {
                    "detail": "Invalid username/email or password."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        token, created = Token.objects.get_or_create(
            user=user
        )

        return Response({
            "message": "Login successful.",
            "token": token.key,
            "user": UserSerializer(user).data
        })

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()

        return Response({
            "message": "Logged out successfully."
        })

class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)

        return Response(serializer.data)