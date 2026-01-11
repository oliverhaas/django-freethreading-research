"""Celery test fixtures."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture
def celery_config(valkey_container: tuple[str, int]) -> dict[str, Any]:
    """Configure Celery to use Valkey as broker.

    This fixture is used by celery.contrib.pytest's celery_app fixture.

    Args:
        valkey_container: Tuple of (host, port) from valkey_container fixture.

    Returns:
        Celery configuration dictionary.
    """
    host, port = valkey_container
    return {
        "broker_url": f"redis://{host}:{port}/0",
        "result_backend": f"redis://{host}:{port}/1",
        "task_always_eager": False,
        "task_eager_propagates": True,
    }


@pytest.fixture
def celery_includes() -> list[str]:
    """Modules to import when the worker starts.

    This ensures our task modules are loaded.
    """
    return ["core.tasks"]


@pytest.fixture
def cleanup_async_results() -> Generator[None]:
    """Cleanup async results to prevent error messages during teardown."""
    import gc

    from celery.result import AsyncResult

    yield

    gc.collect()
    async_results = [obj for obj in gc.get_objects() if isinstance(obj, AsyncResult)]

    for async_result in async_results:
        if async_result.backend is not None:
            async_result.forget()
            async_result.backend = None


@pytest.fixture
def clear_kombu_global_event_loop() -> Generator[None]:
    """Clear kombu's global event loop to prevent reuse of closed hubs between test runs."""
    from kombu.asynchronous import set_event_loop

    yield

    set_event_loop(None)


@pytest.fixture
def celery_app(
    celery_app: Any,
    valkey_container: tuple[str, int],
    clear_valkey: None,
    cleanup_async_results: None,
    clear_kombu_global_event_loop: None,
) -> Any:
    """Override celery_app to ensure proper cleanup.

    The clear_valkey fixture ensures each test starts with a clean Valkey state.
    The extra fixture dependencies ensure proper teardown order.
    """
    return celery_app


@pytest.fixture
def celery_worker(
    celery_app: Any,
    celery_includes: list[str],
    celery_worker_pool: str,
    celery_worker_parameters: dict[str, Any],
) -> Generator[Any]:
    """Override celery_worker to use our custom celery_app."""
    from celery.contrib.pytest import NO_WORKER
    from celery.contrib.testing import worker

    if not NO_WORKER:
        for module in celery_includes:
            celery_app.loader.import_task_module(module)
        with worker.start_worker(
            celery_app,
            pool=celery_worker_pool,
            shutdown_timeout=30.0,
            **celery_worker_parameters,
        ) as w:
            yield w
