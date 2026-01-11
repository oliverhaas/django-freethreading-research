"""Pytest configuration for Django Free-Threading Research.

This conftest.py starts testcontainers and configures Django to use them.
The django_db_modify_db_settings fixture is the key - it runs before any
database access and allows us to configure settings.DATABASES with container info.
"""
from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from pytest_django.plugin import DjangoDbBlocker


# Session-scoped container instances (started once, reused across all tests)
_db_container = None
_valkey_container = None


def pytest_configure(config) -> None:
    """Print free-threading status."""
    if hasattr(sys, "_is_gil_enabled"):
        gil_enabled = sys._is_gil_enabled()
        print(f"\n{'='*60}")
        print(f"Python Version: {sys.version}")
        print(f"GIL Enabled: {gil_enabled}")
        print(f"Free-Threading: {'DISABLED' if gil_enabled else 'ENABLED'}")
        print(f"{'='*60}\n")
    else:
        print(f"\n{'='*60}")
        print(f"Python Version: {sys.version}")
        print("Free-Threading: NOT AVAILABLE (Python < 3.13)")
        print(f"{'='*60}\n")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers."""
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        if "e2e" in str(item.fspath):
            item.add_marker(pytest.mark.e2e)
        if "freethreading" in str(item.fspath):
            item.add_marker(pytest.mark.freethreading)
        if "unit" in str(item.fspath):
            item.add_marker(pytest.mark.unit)


def _start_containers():
    """Start PostgreSQL and Valkey containers if not already running."""
    global _db_container, _valkey_container

    if _db_container is None:
        from testcontainers.postgres import PostgresContainer

        _db_container = PostgresContainer(
            image="postgres:16-alpine",
            username="test",
            password="test",
            dbname="test",
        )
        _db_container.start()

        # Set environment variables for any code that reads them
        os.environ["TEST_DB_HOST"] = _db_container.get_container_host_ip()
        os.environ["TEST_DB_PORT"] = str(_db_container.get_exposed_port(5432))
        os.environ["TEST_DB_NAME"] = "test"
        os.environ["TEST_DB_USER"] = "test"
        os.environ["TEST_DB_PASSWORD"] = "test"

        print(f"\n[testcontainers] PostgreSQL started at {os.environ['TEST_DB_HOST']}:{os.environ['TEST_DB_PORT']}")

    if _valkey_container is None:
        from testcontainers.core.container import DockerContainer
        from testcontainers.core.waiting_utils import wait_for_logs

        _valkey_container = DockerContainer("valkey/valkey:latest")
        _valkey_container.with_exposed_ports(6379)
        _valkey_container.start()
        wait_for_logs(_valkey_container, "Ready to accept connections")

        # Set environment variables for any code that reads them
        os.environ["TEST_VALKEY_HOST"] = _valkey_container.get_container_host_ip()
        os.environ["TEST_VALKEY_PORT"] = str(_valkey_container.get_exposed_port(6379))

        print(f"[testcontainers] Valkey started at {os.environ['TEST_VALKEY_HOST']}:{os.environ['TEST_VALKEY_PORT']}\n")


def _stop_containers():
    """Stop containers."""
    global _db_container, _valkey_container

    if _db_container is not None:
        _db_container.stop()
        _db_container = None

    if _valkey_container is not None:
        _valkey_container.stop()
        _valkey_container = None


def pytest_sessionfinish(session, exitstatus):
    """Stop containers when pytest session ends."""
    _stop_containers()


# Fixture to get database config from environment
@pytest.fixture(scope="session")
def db_container() -> dict[str, Any]:
    """Get database connection configuration from running container."""
    # Ensure containers are started
    _start_containers()

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["TEST_DB_NAME"],
        "USER": os.environ["TEST_DB_USER"],
        "PASSWORD": os.environ["TEST_DB_PASSWORD"],
        "HOST": os.environ["TEST_DB_HOST"],
        "PORT": os.environ["TEST_DB_PORT"],
        "ATOMIC_REQUESTS": False,
        "AUTOCOMMIT": True,
        "CONN_MAX_AGE": 0,
        "CONN_HEALTH_CHECKS": False,
        "TIME_ZONE": None,
        "OPTIONS": {},
        "TEST": {
            "MIRROR": None,
        },
    }


@pytest.fixture(scope="session")
def valkey_container() -> tuple[str, int]:
    """Get Valkey connection info from running container."""
    # Ensure containers are started
    _start_containers()

    return os.environ["TEST_VALKEY_HOST"], int(os.environ["TEST_VALKEY_PORT"])


# Create pytest fixtures from factories
# Imports are done inside fixtures to ensure Django is set up first
@pytest.fixture
def user_factory():
    """Return UserFactory for creating users."""
    from tests.fixtures.factories import UserFactory
    return UserFactory


@pytest.fixture
def category_factory():
    """Return CategoryFactory for creating categories."""
    from tests.fixtures.factories import CategoryFactory
    return CategoryFactory


@pytest.fixture
def item_factory():
    """Return ItemFactory for creating items."""
    from tests.fixtures.factories import ItemFactory
    return ItemFactory


@pytest.fixture
def tag_factory():
    """Return TagFactory for creating tags."""
    from tests.fixtures.factories import TagFactory
    return TagFactory


@pytest.fixture
def counter_factory():
    """Return CounterFactory for creating counters."""
    from tests.fixtures.factories import CounterFactory
    return CounterFactory


@pytest.fixture
def user(user_factory):
    """Create a single user."""
    return user_factory()


@pytest.fixture
def category(category_factory):
    """Create a single category."""
    return category_factory()


@pytest.fixture
def item(item_factory):
    """Create a single item."""
    return item_factory()


@pytest.fixture
def counter(counter_factory):
    """Create a single counter."""
    return counter_factory()


# Enable celery.contrib.pytest plugin for celery_app and celery_worker fixtures
pytest_plugins = ("celery.contrib.pytest",)
