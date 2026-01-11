"""Tests for concurrent HTTP request handling.

Note: These tests require PostgreSQL for proper concurrent testing.
The freethreading conftest.py configures testcontainers PostgreSQL automatically.
"""
import asyncio
import sys
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

# Skip if not free-threaded Python
pytestmark = pytest.mark.skipif(
    not hasattr(sys, "_is_gil_enabled") or sys._is_gil_enabled(),
    reason="Requires free-threaded Python with GIL disabled",
)


@pytest.mark.django_db(transaction=True)
class TestConcurrentRequests:
    """Tests for handling concurrent HTTP requests."""

    @pytest.fixture
    def live_server(self, live_server):
        """Get live server URL."""
        return live_server

    def test_concurrent_health_checks(self, live_server):
        """Test many concurrent requests to health check endpoint."""
        url = f"{live_server.url}/health/"
        num_requests = 50
        results = []

        def make_request():
            response = httpx.get(url, timeout=10)
            results.append(response.status_code)

        with ThreadPoolExecutor(max_workers=20) as executor:
            list(executor.map(lambda _: make_request(), range(num_requests)))

        print(f"\nCompleted {len(results)} requests")
        print(f"Success rate: {sum(1 for r in results if r == 200) / len(results) * 100:.1f}%")
        assert all(status == 200 for status in results)

    def test_concurrent_sync_requests(self, live_server, item_factory):
        """Test concurrent sync requests with DB access."""
        # Create test data
        items = [item_factory() for _ in range(10)]

        url = f"{live_server.url}/items/"
        num_requests = 30
        results = []

        def make_request():
            response = httpx.get(url, timeout=10)
            results.append(response.status_code)

        with ThreadPoolExecutor(max_workers=15) as executor:
            list(executor.map(lambda _: make_request(), range(num_requests)))

        print(f"\nCompleted {len(results)} requests")
        assert all(status == 200 for status in results)

    def test_concurrent_counter_increments(self, live_server, counter_factory):
        """Test concurrent POST requests to counter increment."""
        counter = counter_factory(value=0)
        url = f"{live_server.url}/api/counter/{counter.pk}/atomic-increment/"
        num_requests = 100
        results = []

        def increment():
            response = httpx.post(url, timeout=10)
            results.append(response.status_code)

        with ThreadPoolExecutor(max_workers=20) as executor:
            list(executor.map(lambda _: increment(), range(num_requests)))

        counter.refresh_from_db()
        print(f"\nFinal counter value: {counter.value}")
        print(f"Expected: {num_requests}")
        assert counter.value == num_requests
        assert all(status == 200 for status in results)

    def test_concurrent_detail_views(self, live_server, item_factory):
        """Test concurrent requests to item detail views."""
        items = [item_factory() for _ in range(5)]
        num_requests_per_item = 20
        results = []

        def fetch_item(item):
            url = f"{live_server.url}/items/{item.slug}/"
            response = httpx.get(url, timeout=10)
            results.append((item.pk, response.status_code))

        with ThreadPoolExecutor(max_workers=20) as executor:
            tasks = [item for item in items for _ in range(num_requests_per_item)]
            list(executor.map(fetch_item, tasks))

        print(f"\nCompleted {len(results)} requests")
        assert all(status == 200 for _, status in results)

        # Check view counts were incremented
        for item in items:
            item.refresh_from_db()
            print(f"Item {item.pk} view count: {item.view_count}")
            # Due to atomic increments, should be exactly num_requests_per_item
            assert item.view_count == num_requests_per_item


@pytest.mark.django_db(transaction=True)
class TestAsyncViews:
    """Tests for async view handling under concurrency."""

    @pytest.fixture
    def live_server(self, live_server):
        """Get live server URL."""
        return live_server

    @pytest.mark.asyncio
    async def test_concurrent_async_view(self, live_server):
        """Test concurrent requests to async view."""
        url = f"{live_server.url}/api/async/"
        num_requests = 30

        async with httpx.AsyncClient() as client:
            tasks = [client.get(url, timeout=10) for _ in range(num_requests)]
            responses = await asyncio.gather(*tasks)

        print(f"\nCompleted {len(responses)} async requests")
        assert all(r.status_code == 200 for r in responses)

        # Check response times
        elapsed_times = [r.json()["elapsed_ms"] for r in responses]
        avg_time = sum(elapsed_times) / len(elapsed_times)
        print(f"Average response time: {avg_time:.2f}ms")

    @pytest.mark.asyncio
    async def test_async_parallel_db_view(self, live_server, item_factory):
        """Test async view with parallel database operations."""
        # Create test data
        for _ in range(10):
            item_factory()

        url = f"{live_server.url}/api/async/parallel-db/"
        num_requests = 20

        async with httpx.AsyncClient() as client:
            tasks = [client.get(url, timeout=10) for _ in range(num_requests)]
            responses = await asyncio.gather(*tasks)

        assert all(r.status_code == 200 for r in responses)

        # Verify all got the same counts
        totals = [r.json()["total"] for r in responses]
        assert len(set(totals)) == 1  # All should report same total

    @pytest.mark.asyncio
    async def test_cpu_bound_async_view(self, live_server):
        """Test CPU-bound operations in async view."""
        url = f"{live_server.url}/api/async/cpu-bound/"
        num_requests = 8

        async with httpx.AsyncClient() as client:
            tasks = [client.get(f"{url}?n=25", timeout=30) for _ in range(num_requests)]
            responses = await asyncio.gather(*tasks)

        assert all(r.status_code == 200 for r in responses)

        # All should return fib(25) = 75025
        results = [r.json()["result"] for r in responses]
        assert all(r == 75025 for r in results)

        elapsed_times = [r.json()["elapsed_ms"] for r in responses]
        print(f"\nCPU-bound async view times: {elapsed_times}")
