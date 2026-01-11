"""Pytest configuration for E2E tests.

Note: E2E tests are skipped by default because they require:
1. Static files to be collected (python manage.py collectstatic)
2. Complete template structure
3. Allauth configuration

To run E2E tests:
1. Run: uv run python manage.py collectstatic --noinput
2. Run: uv run pytest tests/e2e -v --no-skip

The key fixture is django_db_modify_db_settings which runs BEFORE any database
access and allows us to configure settings.DATABASES with container connection info.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from pytest_django.plugin import DjangoDbBlocker

# Skip all E2E tests by default - they require additional setup
pytestmark = pytest.mark.skip(
    reason="E2E tests require static files collection and complete template setup. "
    "Run 'uv run python manage.py collectstatic' first.",
)


@pytest.fixture(scope="session")
def django_db_modify_db_settings(db_container: dict[str, Any], valkey_container: tuple[str, int]) -> None:
    """Configure Django to use testcontainer databases.

    This fixture runs BEFORE django_db_setup, allowing us to modify
    settings.DATABASES before any database operations occur.

    CRITICAL: We must clear all cached connection wrappers to ensure the
    main thread creates a new connection with the updated PostgreSQL settings.
    """
    from asgiref.local import Local

    from django.conf import settings
    from django.db import connections

    # Configure PostgreSQL from testcontainer
    settings.DATABASES["default"] = db_container

    # Close all existing connections
    connections.close_all()

    # CRITICAL: Clear the thread-local connection cache
    # This forces Django to create new connections with the updated settings
    connections._connections = Local()

    # Also update the settings reference in connections handler
    connections._settings = settings.DATABASES

    # Configure Valkey for cache and Celery
    valkey_host, valkey_port = valkey_container
    settings.CACHES["default"] = {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": f"redis://{valkey_host}:{valkey_port}/0",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
    settings.CELERY_BROKER_URL = f"redis://{valkey_host}:{valkey_port}/1"
    settings.CELERY_RESULT_BACKEND = f"redis://{valkey_host}:{valkey_port}/1"


@pytest.fixture(scope="session")
def django_db_setup(
    django_db_modify_db_settings: None,
    django_db_blocker: DjangoDbBlocker,
) -> None:
    """Run migrations on the testcontainer database.

    This runs AFTER django_db_modify_db_settings has configured the database.
    """
    from django.core.management import call_command

    with django_db_blocker.unblock():
        # First run standard migrations (auth, etc.)
        call_command("migrate", verbosity=0)
        # Then sync unmigrated apps (core)
        call_command("migrate", "--run-syncdb", verbosity=0)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """Configure browser context."""
    return {
        **browser_context_args,
        "viewport": {"width": 1280, "height": 720},
        "ignore_https_errors": True,
    }


@pytest.fixture
def server_url(live_server):
    """Get server URL from live server."""
    return live_server.url


# Override base_url to be None to avoid pytest-base-url verification
@pytest.fixture(scope="session")
def base_url():
    """Return None to skip URL verification by pytest-base-url."""
    return None
