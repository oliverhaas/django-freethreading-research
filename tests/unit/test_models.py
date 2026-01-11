"""Unit tests for models."""
import pytest

from core.models import Category, Counter, Item


@pytest.mark.django_db
class TestCategory:
    """Tests for Category model."""

    def test_create_category(self, category_factory):
        """Test creating a category."""
        category = category_factory(name="Test Category", slug="test-category")
        assert category.pk is not None
        assert category.name == "Test Category"
        assert category.slug == "test-category"

    def test_category_str(self, category_factory):
        """Test category string representation."""
        category = category_factory(name="Test Category")
        assert str(category) == "Test Category"


@pytest.mark.django_db
class TestItem:
    """Tests for Item model."""

    def test_create_item(self, item_factory):
        """Test creating an item."""
        item = item_factory(title="Test Item", slug="test-item")
        assert item.pk is not None
        assert item.title == "Test Item"
        assert item.slug == "test-item"
        assert item.status == Item.Status.DRAFT

    def test_item_str(self, item_factory):
        """Test item string representation."""
        item = item_factory(title="Test Item")
        assert str(item) == "Test Item"

    def test_item_get_absolute_url(self, item_factory):
        """Test item absolute URL."""
        item = item_factory(slug="test-item")
        assert item.get_absolute_url() == "/items/test-item/"

    def test_item_status_choices(self, item_factory):
        """Test item status choices."""
        draft = item_factory(status=Item.Status.DRAFT)
        published = item_factory(status=Item.Status.PUBLISHED)
        archived = item_factory(status=Item.Status.ARCHIVED)

        assert draft.status == "draft"
        assert published.status == "published"
        assert archived.status == "archived"


@pytest.mark.django_db
class TestCounter:
    """Tests for Counter model."""

    def test_create_counter(self, counter_factory):
        """Test creating a counter."""
        counter = counter_factory(name="test-counter", value=0)
        assert counter.pk is not None
        assert counter.name == "test-counter"
        assert counter.value == 0

    def test_counter_str(self, counter_factory):
        """Test counter string representation."""
        counter = counter_factory(name="test-counter", value=42)
        assert str(counter) == "test-counter: 42"

    def test_counter_increment(self, counter_factory):
        """Test non-atomic counter increment."""
        counter = counter_factory(value=0)
        counter.increment()
        assert counter.value == 1

    def test_counter_atomic_increment(self, counter_factory):
        """Test atomic counter increment."""
        counter = counter_factory(value=0)
        counter.atomic_increment()
        assert counter.value == 1


@pytest.mark.django_db
class TestTag:
    """Tests for Tag model."""

    def test_create_tag(self, tag_factory):
        """Test creating a tag."""
        tag = tag_factory(name="test-tag")
        assert tag.pk is not None
        assert tag.name == "test-tag"

    def test_tag_item_relationship(self, tag_factory, item_factory):
        """Test tag-item M2M relationship."""
        tag = tag_factory(name="test-tag")
        item = item_factory()

        tag.items.add(item)

        assert item in tag.items.all()
        assert tag in item.tags.all()
