"""Custom middleware for testing."""
import threading
import time
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse


class RequestTimingMiddleware:
    """Middleware to measure request processing time."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        start_time = time.perf_counter()
        response = self.get_response(request)
        elapsed = time.perf_counter() - start_time
        response["X-Request-Time-Ms"] = str(round(elapsed * 1000, 2))
        return response


class ThreadInfoMiddleware:
    """Middleware to add thread information to response headers."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        thread = threading.current_thread()
        response["X-Thread-Name"] = thread.name
        response["X-Thread-Id"] = str(thread.ident)
        return response
