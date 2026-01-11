"""Integration tests for Celery with real worker."""
import pytest

from core.tasks import add, cpu_intensive_task, increment_counter


@pytest.mark.integration
class TestCeleryTasks:
    """Tests for Celery task execution with real worker."""

    def test_add_task(self, celery_app, celery_worker):
        """Test simple add task execution."""
        result = add.delay(2, 3)
        assert result.get(timeout=10) == 5

    def test_cpu_intensive_task(self, celery_app, celery_worker):
        """Test CPU intensive task execution."""
        result = cpu_intensive_task.delay(20)
        assert result.get(timeout=30) == 6765  # fib(20) = 6765

    @pytest.mark.django_db(transaction=True)
    @pytest.mark.skip(
        reason="Celery worker runs in separate thread without access to "
        "testcontainer database configuration. Celery tasks with DB access "
        "require container-based Celery worker or shared DB config.",
    )
    def test_increment_counter_task(self, celery_app, celery_worker, counter_factory):
        """Test counter increment task."""
        counter = counter_factory(value=0)
        result = increment_counter.delay(counter.pk, times=5)
        result.get(timeout=10)

        counter.refresh_from_db()
        assert counter.value == 5


@pytest.mark.integration
class TestCeleryTaskChaining:
    """Tests for Celery task chaining."""

    def test_task_chain(self, celery_app, celery_worker):
        """Test task chaining."""
        from celery import chain

        result = chain(add.s(2, 3), add.s(5))()
        assert result.get(timeout=10) == 10  # (2+3) + 5 = 10

    def test_task_group(self, celery_app, celery_worker):
        """Test task group."""
        from celery import group

        result = group(add.s(i, i) for i in range(5))()
        values = result.get(timeout=10)
        assert values == [0, 2, 4, 6, 8]
