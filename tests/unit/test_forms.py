"""Unit tests for forms."""
import pytest

from core.forms import CategoryForm, ItemForm
from core.models import Item


@pytest.mark.django_db
class TestItemForm:
    """Tests for ItemForm."""

    def test_valid_form(self, category_factory):
        """Test valid item form."""
        category = category_factory()
        form = ItemForm(
            data={
                "title": "Test Item Title",
                "content": "This is test content that is long enough for validation.",
                "status": Item.Status.DRAFT,
                "category": category.pk,
                "is_featured": False,
            },
        )
        assert form.is_valid(), form.errors

    def test_title_too_short(self, category_factory):
        """Test title minimum length validation."""
        category = category_factory()
        form = ItemForm(
            data={
                "title": "Hi",
                "content": "Test content",
                "status": Item.Status.DRAFT,
                "category": category.pk,
            },
        )
        assert not form.is_valid()
        assert "title" in form.errors

    def test_published_requires_long_content(self, category_factory):
        """Test published status requires longer content."""
        category = category_factory()
        form = ItemForm(
            data={
                "title": "Test Item Title",
                "content": "Short content",
                "status": Item.Status.PUBLISHED,
                "category": category.pk,
            },
        )
        assert not form.is_valid()
        assert "__all__" in form.errors

    def test_form_creates_slug(self, category_factory, user_factory):
        """Test form creates slug from title."""
        category = category_factory()
        user = user_factory()
        form = ItemForm(
            data={
                "title": "Test Item Title",
                "content": "This is test content that is long enough for validation purposes.",
                "status": Item.Status.DRAFT,
                "category": category.pk,
                "is_featured": False,
            },
        )
        assert form.is_valid()
        item = form.save(commit=False)
        item.author = user
        item.save()
        assert item.slug == "test-item-title"


@pytest.mark.django_db
class TestCategoryForm:
    """Tests for CategoryForm."""

    def test_valid_form(self):
        """Test valid category form."""
        form = CategoryForm(
            data={
                "name": "Test Category",
                "description": "Test description",
            },
        )
        assert form.is_valid(), form.errors

    def test_duplicate_category_name(self, category_factory):
        """Test duplicate category name validation."""
        category_factory(name="Existing Category", slug="existing-category")
        form = CategoryForm(
            data={
                "name": "Existing Category",
                "description": "Test description",
            },
        )
        assert not form.is_valid()
        assert "name" in form.errors
