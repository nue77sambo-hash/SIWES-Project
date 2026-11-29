from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from django.contrib.auth.models import User

from .models import (
    Category,
    Tag,
    Book,
    BookCopy,
    SavedBook,
    BookRequest
)

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = "__all__"


class BookCopySerializer(serializers.ModelSerializer):
    book_id = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.all(),
        source="book",
        write_only=True
    ) # allows frontend identify the book associated with a physical copy using database ID

    book_title = serializers.CharField(
        source="book.title",
        read_only=True
    ) #exposes the title of the related book

    class Meta:
        model = BookCopy
        fields = [
            "id",
            "book_id",
            "book_title",
            "copy_code",
            "status",
            "added_at"
        ]
        read_only_fields = ["id", "added_at"]


# main catalogue records
class BookSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True) # nested serialization
    category_id = serializers.PrimaryKeyRelatedField( # allows submission using ID
        queryset=Category.objects.all(),
        source="category",
        write_only=True
    )

    tags = TagSerializer(many=True, read_only=True) # nested tags
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        many=True,
        source="tags",
        write_only=True,
        required=False
    )

    available_copies = serializers.IntegerField(read_only=True) # available copies

    copies = BookCopySerializer(many=True, read_only=True) # nested copies

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "author",
            "description",
            "publisher",
            "edition",
            "publication_year",
            "cover_image",
            "category",
            "category_id",
            "tags",
            "tag_ids",
            "available_copies",
            "copies",
            "created_at",
            "updated_at"
        ]

"""
my serializer exposes both readable nested data and writable foreign-key identifiers.
example:
 - category displays category details
 - category_id accepts the category ID
 - tags displays tag objects
 - tag_ids accepts tag IDs
"""

class SavedBookSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.all(),
        source="book",
        write_only=True
    )

    class Meta:
        model = SavedBook
        fields = ["id", "book", "book_id", "saved_at"]
        read_only_fields = ["id", "saved_at"]

class BookRequestSerializer(serializers.ModelSerializer):
    book = BookSerializer(read_only=True)

    book_id = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.all(),
        source="book",
        write_only=True
    )

    assigned_copy = BookCopySerializer(read_only=True)

    class Meta:
        model = BookRequest
        fields = [
            "id",
            "book",
            "book_id",
            "assigned_copy",
            "status",
            "requested_at",
            "updated_at"
        ]

        read_only_fields = [
            "id",
            "status",
            "assigned_copy",
            "requested_at",
            "updated_at"
        ]
    # what the user can and cannot do

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password] # Django's configured password validation rules
    )

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]
        read_only_fields = ["id"]

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email"] # password unexposed
        read_only_fields = fields