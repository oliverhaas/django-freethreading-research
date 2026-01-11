"""Testcontainer fixtures for PostgreSQL and Valkey."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from testcontainers.core.container import DockerContainer
from testcontainers.core.waiting_utils import wait_for_logs
from testcontainers.postgres import PostgresContainer

if TYPE_CHECKING:
    from collections.abc import Generator

    import redis


POSTGRES_IMAGE = "postgres:16"
VALKEY_IMAGE = "valkey/valkey:latest"


@pytest.fixture(scope="session")
def db_container() -> Generator[dict[str, Any]]:
    """Start PostgreSQL container for integration tests.

    Yields:
        Database connection configuration dict.
    """
    with PostgresContainer(POSTGRES_IMAGE) as postgres:
        yield {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": postgres.dbname,
            "USER": postgres.username,
            "PASSWORD": postgres.password,
            "HOST": postgres.get_container_host_ip(),
            "PORT": postgres.get_exposed_port(5432),
            "ATOMIC_REQUESTS": False,
            "AUTOCOMMIT": True,
            "CONN_MAX_AGE": 0,
            "CONN_HEALTH_CHECKS": False,
            "TIME_ZONE": None,
            "OPTIONS": {},
            "TEST": {},
        }


@pytest.fixture(scope="session")
def valkey_container() -> Generator[tuple[str, int]]:
    """Start Valkey container for caching tests.

    Yields:
        Tuple of (host, port) for the Valkey container.
    """
    with DockerContainer(VALKEY_IMAGE).with_exposed_ports(6379) as container:
        wait_for_logs(container, "Ready to accept connections")
        host = container.get_container_host_ip()
        port = int(container.get_exposed_port(6379))
        yield host, port


@pytest.fixture
def valkey_client(valkey_container: tuple[str, int]) -> Generator[redis.Redis]:
    """Create Redis client connected to Valkey test container.

    Args:
        valkey_container: Tuple of (host, port) from valkey_container fixture.

    Yields:
        Connected Redis client (compatible with Valkey).
    """
    import redis as redis_lib

    host, port = valkey_container
    client = redis_lib.Redis(host=host, port=port, decode_responses=True)
    yield client
    client.flushall()
    client.close()


@pytest.fixture
def clear_valkey(valkey_client: redis.Redis) -> None:
    """Clear Valkey database before each test.

    This fixture ensures tests start with a clean state.
    """
    valkey_client.flushdb()
