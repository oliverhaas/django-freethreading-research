"""Integration tests for Django transactions."""
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import IntegrityError, transaction

from core.models import Category, Counter, Item


@pytest.mark.django_db(transaction=True)
class TestTransactions:
    """Tests for database transactions."""

    def test_atomic_block(self, user_factory, category_factory):
        """Test atomic transaction block."""
        user = user_factory()
        category = category_factory()

        with transaction.atomic():
            item = Item.objects.create(
                title="Atomic Item",
                slug="atomic-item",
                content="Atomic content",
                category=category,
                author=user,
            )

        assert Item.objects.filter(pk=item.pk).exists()

    def test_atomic_rollback(self, user_factory, category_factory):
        """Test atomic transaction rollback."""
        user = user_factory()
        category = category_factory()

        try:
            with transaction.atomic():
                Item.objects.create(
                    title="Rollback Item",
                    slug="rollback-item",
                    content="Rollback content",
                    category=category,
                    author=user,
                )
                raise ValueError("Force rollback")
        except ValueError:
            pass

        assert not Item.objects.filter(slug="rollback-item").exists()

    def test_savepoint(self, user_factory, category_factory):
        """Test transaction savepoints."""
        user = user_factory()
        category = category_factory()

        with transaction.atomic():
            Item.objects.create(
                title="Outer Item",
                slug="outer-item",
                content="Outer content",
                category=category,
                author=user,
            )

            try:
                with transaction.atomic():
                    Item.objects.create(
                        title="Inner Item",
                        slug="inner-item",
                        content="Inner content",
                        category=category,
                        author=user,
                    )
                    raise ValueError("Force inner rollback")
            except ValueError:
                pass

        # Outer item should exist, inner should not
        assert Item.objects.filter(slug="outer-item").exists()
        assert not Item.objects.filter(slug="inner-item").exists()


@pytest.mark.django_db(transaction=True)
class TestConcurrentTransactions:
    """Tests for concurrent transaction handling.

    Note: Concurrent tests are skipped in integration tests because Django's
    thread-local database connections don't properly pick up runtime-modified
    database settings from testcontainers. The freethreading tests use
    environment-based configuration and properly test concurrent scenarios.
    """

    @pytest.mark.skip(
        reason="Django thread-local connections don't pick up runtime-modified "
        "testcontainer settings. See freethreading tests for concurrent coverage.",
    )
    def test_concurrent_transactions(self, user_factory, category_factory):
        """Test concurrent transactions."""
        from django.db import close_old_connections

        user = user_factory()
        category = category_factory()
        num_transactions = 10  # Reduced for connection limits

        def create_item_in_transaction(i):
            close_old_connections()
            with transaction.atomic():
                Item.objects.create(
                    title=f"Transaction Item {i}",
                    slug=f"transaction-item-{i}",
                    content="Transaction content",
                    category=category,
                    author=user,
                )
            close_old_connections()

        with ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(create_item_in_transaction, range(num_transactions)))

        assert Item.objects.filter(slug__startswith="transaction-item-").count() == num_transactions

    @pytest.mark.skip(
        reason="Django thread-local connections don't pick up runtime-modified "
        "testcontainer settings. See freethreading tests for concurrent coverage.",
    )
    def test_select_for_update(self, counter_factory):
        """Test SELECT FOR UPDATE locking."""
        from django.db import close_old_connections

        counter = counter_factory(value=0)
        num_updates = 10  # Reduced for connection limits

        def update_with_lock():
            close_old_connections()
            with transaction.atomic():
                locked_counter = Counter.objects.select_for_update().get(pk=counter.pk)
                locked_counter.value += 1
                locked_counter.save()
            close_old_connections()

        threads = [threading.Thread(target=update_with_lock) for _ in range(num_updates)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        counter.refresh_from_db()
        assert counter.value == num_updates
