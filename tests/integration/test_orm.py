"""Integration tests for Django ORM with real PostgreSQL."""
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from core.models import Category, Counter, Item, Tag


@pytest.mark.django_db(transaction=True)
class TestORMCRUD:
    """Tests for ORM CRUD operations with real database."""

    def test_create_item(self, user_factory, category_factory):
        """Test creating an item with real database."""
        user = user_factory()
        category = category_factory()

        item = Item.objects.create(
            title="Test Item",
            slug="test-item",
            content="Test content",
            category=category,
            author=user,
        )

        assert item.pk is not None
        assert Item.objects.filter(pk=item.pk).exists()

    def test_update_item(self, item_factory):
        """Test updating an item."""
        item = item_factory(title="Original Title")

        Item.objects.filter(pk=item.pk).update(title="Updated Title")

        item.refresh_from_db()
        assert item.title == "Updated Title"

    def test_delete_item(self, item_factory):
        """Test deleting an item."""
        item = item_factory()
        item_pk = item.pk

        item.delete()

        assert not Item.objects.filter(pk=item_pk).exists()

    def test_bulk_create(self, user_factory, category_factory):
        """Test bulk create operation."""
        user = user_factory()
        category = category_factory()

        items = [
            Item(
                title=f"Bulk Item {i}",
                slug=f"bulk-item-{i}",
                content="Bulk content",
                category=category,
                author=user,
            )
            for i in range(100)
        ]

        Item.objects.bulk_create(items)

        assert Item.objects.filter(slug__startswith="bulk-item-").count() == 100


@pytest.mark.django_db(transaction=True)
class TestORMRelationships:
    """Tests for ORM relationships."""

    def test_foreign_key_relationship(self, item_factory, category_factory):
        """Test foreign key relationship."""
        category = category_factory(name="Test Category")
        item = item_factory(category=category)

        assert item.category == category
        assert item in category.items.all()

    def test_many_to_many_relationship(self, item_factory, tag_factory):
        """Test M2M relationship."""
        item = item_factory()
        tags = [tag_factory() for _ in range(5)]

        for tag in tags:
            tag.items.add(item)

        assert item.tags.count() == 5
        for tag in tags:
            assert item in tag.items.all()


@pytest.mark.django_db(transaction=True)
class TestGetOrCreate:
    """Tests for get_or_create operation."""

    def test_get_or_create_creates_new(self):
        """Test get_or_create creates new object."""
        tag, created = Tag.objects.get_or_create(name="new-tag")
        assert created is True
        assert tag.name == "new-tag"

    def test_get_or_create_gets_existing(self, tag_factory):
        """Test get_or_create gets existing object."""
        existing = tag_factory(name="existing-tag")
        tag, created = Tag.objects.get_or_create(name="existing-tag")
        assert created is False
        assert tag.pk == existing.pk


@pytest.mark.django_db(transaction=True)
class TestConcurrentORM:
    """Tests for concurrent ORM operations.

    Note: Concurrent tests are skipped in integration tests because Django's
    thread-local database connections don't properly pick up runtime-modified
    database settings from testcontainers. The freethreading tests use
    environment-based configuration and properly test concurrent scenarios.
    """

    @pytest.mark.skip(
        reason="Django thread-local connections don't pick up runtime-modified "
        "testcontainer settings. See freethreading tests for concurrent coverage.",
    )
    def test_concurrent_reads(self, item_factory):
        """Test concurrent read operations."""
        items = [item_factory() for _ in range(10)]
        results = []

        def read_items():
            count = Item.objects.count()
            results.append(count)

        threads = [threading.Thread(target=read_items) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert all(r == 10 for r in results)

    @pytest.mark.skip(
        reason="Django thread-local connections don't pick up runtime-modified "
        "testcontainer settings. See freethreading tests for concurrent coverage.",
    )
    def test_concurrent_writes(self, user_factory, category_factory):
        """Test concurrent write operations."""
        from django.db import close_old_connections

        user = user_factory()
        category = category_factory()
        num_items = 10  # Reduced for connection limits

        def create_item(i):
            close_old_connections()
            Item.objects.create(
                title=f"Concurrent Item {i}",
                slug=f"concurrent-item-{i}",
                content="Concurrent content",
                category=category,
                author=user,
            )
            close_old_connections()

        with ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(create_item, range(num_items)))

        assert Item.objects.filter(slug__startswith="concurrent-item-").count() == num_items

    @pytest.mark.skip(
        reason="Django thread-local connections don't pick up runtime-modified "
        "testcontainer settings. See freethreading tests for concurrent coverage.",
    )
    def test_concurrent_atomic_updates(self, counter_factory):
        """Test concurrent atomic updates."""
        from django.db import close_old_connections

        counter = counter_factory(value=0)
        num_increments = 10  # Reduced for connection limits

        def atomic_increment():
            close_old_connections()
            counter.atomic_increment()
            close_old_connections()

        threads = [threading.Thread(target=atomic_increment) for _ in range(num_increments)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        counter.refresh_from_db()
        assert counter.value == num_increments
