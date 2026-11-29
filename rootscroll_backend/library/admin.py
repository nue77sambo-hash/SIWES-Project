from django.contrib import admin
from .models import (Category, Tag, Book, BookCopy, SavedBook, BookRequest)

@admin.register(Category) #registers the category model
class CategoryAdmin(admin.ModelAdmin): #associated with CategoryAdmin configuration
    list_display = ("name", "slug") #determines which fields appear as columns
    search_fields = ("name",) #the comma is there because it's a tuple with one item
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name",) #shows tagname
    search_fields = ("name",) #allows admin search


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "author",
        "category",
        "publication_year",
        "available_copies",
    )

    list_filter = ("category", "publication_year")
    search_fields = ("title", "author", "publisher")
    filter_horizontal = ("tags",) #many to manay


@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ("copy_code", "book", "status", "added_at")
    list_filter = ("status",)
    search_fields = ("copy_code", "book__title") #double-underscore searches through relationship btwn BookCopy and Book.


@admin.register(SavedBook)
class SavedBookAdmin(admin.ModelAdmin):
    list_display = ("user", "book", "saved_at")
    search_fields = ("user__username", "book__title") #double-underscore searches the related user's username.


@admin.register(BookRequest)
class BookRequestAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "book",
        "status",
        "requested_at",
    )
    list_filter = ("status",)
    search_fields = ("user__username", "book__title")