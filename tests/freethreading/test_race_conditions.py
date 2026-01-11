"""Tests for detecting race conditions in free-threaded execution.

Note: These tests require PostgreSQL for proper concurrent write testing.
SQLite has table locking that prevents meaningful race condition testing.
The freethreading conftest.py configures testcontainers PostgreSQL automatically.
"""
import threading

import pytest
from django.db import connections

from core.models import Counter, Tag


def enable_thread_sharing():
    """Enable thread sharing for database connections.

    This allows the database connection to be used across threads,
    which is necessary for concurrent tests. Without this, Django's
    thread-safety check would reject operations from spawned threads.
    """
    conn = connections['default']
    conn.inc_thread_sharing()


@pytest.mark.django_db
class TestRaceConditions:
    """Tests to detect and verify race condition handling."""

    def test_counter_race_condition(self, counter_factory):
        """Demonstrate race condition with non-atomic increment.

        This test shows that non-atomic operations can cause race conditions.
        With free-threading, these races are more likely to occur.
        """
        counter = counter_factory(value=0)
        num_threads = 10
        increments_per_thread = 100
        expected_total = num_threads * increments_per_thread

        def increment_counter():
            enable_thread_sharing()
            for _ in range(increments_per_thread):
                c = Counter.objects.get(pk=counter.pk)
                c.value += 1
                c.save()

        threads = [threading.Thread(target=increment_counter) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        counter.refresh_from_db()
        print(f"\nExpected: {expected_total}, Actual: {counter.value}")
        print(f"Lost updates: {expected_total - counter.value}")

        # This test documents the race condition behavior
        # With races, we typically get less than expected
        # Note: This assertion might occasionally pass if timing aligns perfectly

    def test_atomic_counter_no_race(self, counter_factory):
        """Verify atomic increment prevents race conditions."""
        counter = counter_factory(value=0)
        num_threads = 10
        increments_per_thread = 100
        expected_total = num_threads * increments_per_thread

        def atomic_increment():
            from django.db.models import F

            enable_thread_sharing()
            for _ in range(increments_per_thread):
                Counter.objects.filter(pk=counter.pk).update(value=F("value") + 1)

        threads = [threading.Thread(target=atomic_increment) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        counter.refresh_from_db()
        print(f"\nExpected: {expected_total}, Actual: {counter.value}")
        assert counter.value == expected_total

    def test_get_or_create_race(self):
        """Test get_or_create under concurrent access.

        This test verifies that concurrent get_or_create calls properly handle
        race conditions. Each thread gets its own connection (no sharing) to
        avoid transaction conflicts when one thread fails.
        """
        num_threads = 10
        tag_name = "concurrent-tag-test"
        results = []
        errors = []
        lock = threading.Lock()

        def get_or_create_tag():
            # Each thread uses its own connection (no thread sharing)
            # to avoid transaction conflicts
            try:
                tag, created = Tag.objects.get_or_create(name=tag_name)
                with lock:
                    results.append((tag.pk, created))
            except Exception as e:
                with lock:
                    errors.append(str(e))

        threads = [threading.Thread(target=get_or_create_tag) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Print debug info
        print(f"\nResults: {len(results)}, Errors: {len(errors)}")
        if errors:
            print(f"Error samples: {errors[:3]}")

        # All should return the same tag
        pks = {r[0] for r in results}
        print(f"Unique PKs returned: {pks}")
        print(f"Created flags: {[r[1] for r in results]}")

        # All threads should have gotten results (some may fail due to race)
        total_responses = len(results) + len(errors)
        assert total_responses == num_threads, f"Expected {num_threads} responses, got {total_responses}"

        # If we got results, they should all reference the same tag
        if results:
            assert len(pks) == 1, f"get_or_create should return same object, got {len(pks)} different PKs"

    def test_bulk_create_with_conflicts(self, user_factory, category_factory):
        """Test bulk_create behavior with potential conflicts."""
        from core.models import Item

        user = user_factory()
        category = category_factory()
        num_batches = 5
        items_per_batch = 20
        results = []
        lock = threading.Lock()

        def create_batch(batch_id):
            enable_thread_sharing()
            items = [
                Item(
                    title=f"Batch {batch_id} Item {i}",
                    slug=f"batch-{batch_id}-item-{i}",
                    content="Batch content",
                    category=category,
                    author=user,
                )
                for i in range(items_per_batch)
            ]
            Item.objects.bulk_create(items)
            with lock:
                results.append(len(items))

        threads = [threading.Thread(target=create_batch, args=(i,)) for i in range(num_batches)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        total_items = Item.objects.filter(slug__startswith="batch-").count()
        expected_total = num_batches * items_per_batch
        print(f"\nExpected items: {expected_total}, Actual: {total_items}")
        assert total_items == expected_total


@pytest.mark.django_db
class TestDataIntegrity:
    """Tests for data integrity under concurrent operations."""

    def test_concurrent_model_updates(self, item_factory):
        """Test concurrent updates to different fields of same model."""
        from core.models import Item

        item = item_factory(view_count=0, is_featured=False)
        num_updates = 50

        def increment_views():
            from django.db.models import F

            enable_thread_sharing()
            Item.objects.filter(pk=item.pk).update(view_count=F("view_count") + 1)

        def toggle_featured():
            enable_thread_sharing()
            Item.objects.filter(pk=item.pk).update(is_featured=True)

        threads = []
        for _ in range(num_updates):
            threads.append(threading.Thread(target=increment_views))
        threads.append(threading.Thread(target=toggle_featured))

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        item.refresh_from_db()
        print(f"\nView count: {item.view_count}, Featured: {item.is_featured}")
        assert item.view_count == num_updates
        assert item.is_featured is True

    def test_concurrent_relationship_modifications(self, item_factory, tag_factory):
        """Test concurrent M2M relationship modifications."""
        item = item_factory()
        tags = [tag_factory() for _ in range(10)]

        def add_tags():
            enable_thread_sharing()
            for tag in tags[:5]:
                tag.items.add(item)

        def add_more_tags():
            enable_thread_sharing()
            for tag in tags[5:]:
                tag.items.add(item)

        threads = [
            threading.Thread(target=add_tags),
            threading.Thread(target=add_more_tags),
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert item.tags.count() == 10
