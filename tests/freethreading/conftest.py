"""Pytest configuration for free-threading tests.

Free-threading tests require real PostgreSQL for concurrent write testing.
SQLite has table locking that prevents proper race condition testing.

The key fixture is django_db_modify_db_settings which runs BEFORE any database
access and allows us to configure settings.DATABASES with container connection info.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from pytest_django.plugin import DjangoDbBlocker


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
    # Without this, the main thread would keep using its cached SQLite connection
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

    print(f"\n[django_db_modify_db_settings] Configured PostgreSQL: {db_container['HOST']}:{db_container['PORT']}")


@pytest.fixture(scope="session")
def django_db_setup(
    django_db_modify_db_settings: None,
    django_db_blocker: DjangoDbBlocker,
) -> None:
    """Run migrations on the testcontainer database.

    This runs AFTER django_db_modify_db_settings has configured the database.
    """
    from django.conf import settings
    from django.core.management import call_command
    from django.db import connections

    print(f"\n[django_db_setup] Running migrations on: {settings.DATABASES['default']['ENGINE']}")
    print(f"[django_db_setup] Database: {settings.DATABASES['default'].get('HOST', 'N/A')}:{settings.DATABASES['default'].get('PORT', 'N/A')}")

    with django_db_blocker.unblock():
        # First run standard migrations (auth, etc.)
        call_command("migrate", verbosity=1)
        # Then sync unmigrated apps (core)
        call_command("migrate", "--run-syncdb", verbosity=1)
