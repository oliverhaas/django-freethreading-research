"""Integration tests for Django caching with real Valkey."""
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.core.cache import cache


@pytest.mark.django_db(transaction=True)
class TestCacheOperations:
    """Tests for cache operations with real Valkey."""

    def test_cache_set_get(self):
        """Test basic cache set and get."""
        cache.set("test-key", "test-value", timeout=60)
        value = cache.get("test-key")
        assert value == "test-value"

    def test_cache_delete(self):
        """Test cache delete."""
        cache.set("delete-key", "value", timeout=60)
        cache.delete("delete-key")
        assert cache.get("delete-key") is None

    def test_cache_get_or_set(self):
        """Test cache get_or_set."""
        value = cache.get_or_set("new-key", "default-value", timeout=60)
        assert value == "default-value"

        value = cache.get_or_set("new-key", "other-value", timeout=60)
        assert value == "default-value"

    def test_cache_many(self):
        """Test set_many and get_many."""
        data = {"key1": "value1", "key2": "value2", "key3": "value3"}
        cache.set_many(data, timeout=60)

        result = cache.get_many(list(data.keys()))
        assert result == data

    def test_cache_incr_decr(self):
        """Test cache increment and decrement."""
        cache.set("counter", 10, timeout=60)

        cache.incr("counter")
        assert cache.get("counter") == 11

        cache.decr("counter")
        assert cache.get("counter") == 10


@pytest.mark.django_db(transaction=True)
class TestConcurrentCache:
    """Tests for concurrent cache operations."""

    def test_concurrent_reads(self):
        """Test concurrent cache reads."""
        cache.set("concurrent-read", "value", timeout=60)
        results = []

        def read_cache():
            value = cache.get("concurrent-read")
            results.append(value)

        threads = [threading.Thread(target=read_cache) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert all(r == "value" for r in results)

    def test_concurrent_writes(self):
        """Test concurrent cache writes."""
        num_writes = 50

        def write_cache(i):
            cache.set(f"concurrent-write-{i}", f"value-{i}", timeout=60)

        with ThreadPoolExecutor(max_workers=10) as executor:
            list(executor.map(write_cache, range(num_writes)))

        for i in range(num_writes):
            assert cache.get(f"concurrent-write-{i}") == f"value-{i}"

    def test_concurrent_incr(self):
        """Test concurrent cache increment."""
        cache.set("concurrent-counter", 0, timeout=60)
        num_increments = 100

        def incr_cache():
            cache.incr("concurrent-counter")

        threads = [threading.Thread(target=incr_cache) for _ in range(num_increments)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert cache.get("concurrent-counter") == num_increments
