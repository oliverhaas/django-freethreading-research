"""Models for testing Django ORM with free-threading."""
from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse


class Category(models.Model):
    """Category model for testing relationships."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Item(models.Model):
    """Main item model for CRUD testing."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    content = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="items")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="items")
    view_count = models.PositiveIntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["category", "status"]),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("core:item_detail", kwargs={"slug": self.slug})


class Tag(models.Model):
    """Tag model for M2M relationship testing."""

    name = models.CharField(max_length=50, unique=True)
    items = models.ManyToManyField(Item, related_name="tags", blank=True)

    def __str__(self):
        return self.name


class ItemAttachment(models.Model):
    """File attachment model for upload testing."""

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="attachments/%Y/%m/")
    filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    content_type = models.CharField(max_length=100)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename


class Counter(models.Model):
    """Counter model for testing concurrent updates and race conditions."""

    name = models.CharField(max_length=100, unique=True)
    value = models.PositiveIntegerField(default=0)
    version = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.name}: {self.value}"

    def increment(self):
        """Non-atomic increment (for race condition testing)."""
        self.value += 1
        self.save()

    def atomic_increment(self):
        """Atomic increment using F expressions."""
        from django.db.models import F

        Counter.objects.filter(pk=self.pk).update(value=F("value") + 1)
        self.refresh_from_db()


class AuditLog(models.Model):
    """Audit log for testing signal handlers."""

    action = models.CharField(max_length=50)
    model_name = models.CharField(max_length=100)
    object_id = models.PositiveIntegerField()
    data = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.action} {self.model_name}:{self.object_id}"
