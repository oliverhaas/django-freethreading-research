"""Unit tests for middleware."""
import pytest
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
class TestRequestTimingMiddleware:
    """Tests for RequestTimingMiddleware."""

    def test_adds_timing_header(self, client: Client):
        """Test middleware adds X-Request-Time-Ms header."""
        response = client.get(reverse("core:index"))
        assert "X-Request-Time-Ms" in response


@pytest.mark.django_db
class TestThreadInfoMiddleware:
    """Tests for ThreadInfoMiddleware."""

    def test_adds_thread_name_header(self, client: Client):
        """Test middleware adds X-Thread-Name header."""
        response = client.get(reverse("core:index"))
        assert "X-Thread-Name" in response

    def test_adds_thread_id_header(self, client: Client):
        """Test middleware adds X-Thread-Id header."""
        response = client.get(reverse("core:index"))
        assert "X-Thread-Id" in response
