"""Admin configuration for core models."""
from django.contrib import admin

from core.models import AuditLog, Category, Counter, Item, ItemAttachment, Tag


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin for Category model."""

    list_display = ["name", "slug", "created_at"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    """Admin for Item model."""

    list_display = ["title", "status", "category", "author", "view_count", "created_at"]
    list_filter = ["status", "category", "is_featured"]
    search_fields = ["title", "content"]
    prepopulated_fields = {"slug": ("title",)}
    raw_id_fields = ["author"]
    date_hierarchy = "created_at"


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Admin for Tag model."""

    list_display = ["name"]
    search_fields = ["name"]


@admin.register(ItemAttachment)
class ItemAttachmentAdmin(admin.ModelAdmin):
    """Admin for ItemAttachment model."""

    list_display = ["filename", "item", "file_size", "content_type", "uploaded_at"]
    list_filter = ["content_type"]
    search_fields = ["filename"]
    raw_id_fields = ["item"]


@admin.register(Counter)
class CounterAdmin(admin.ModelAdmin):
    """Admin for Counter model."""

    list_display = ["name", "value", "version"]
    search_fields = ["name"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Admin for AuditLog model."""

    list_display = ["action", "model_name", "object_id", "timestamp"]
    list_filter = ["action", "model_name"]
    date_hierarchy = "timestamp"
    readonly_fields = ["action", "model_name", "object_id", "data", "timestamp"]
