"""Unit tests for Celery tasks."""
import pytest

from core.tasks import add, cpu_intensive_task


class TestAddTask:
    """Tests for add task."""

    def test_add_returns_sum(self):
        """Test add task returns sum of two numbers."""
        result = add(2, 3)
        assert result == 5

    def test_add_with_negative_numbers(self):
        """Test add task with negative numbers."""
        result = add(-1, 5)
        assert result == 4

    def test_add_with_zero(self):
        """Test add task with zero."""
        result = add(0, 0)
        assert result == 0


class TestCPUIntensiveTask:
    """Tests for CPU intensive task."""

    def test_cpu_intensive_returns_fibonacci(self):
        """Test CPU intensive task returns Fibonacci number."""
        result = cpu_intensive_task(10)
        assert result == 55  # fib(10) = 55

    def test_cpu_intensive_small_number(self):
        """Test CPU intensive task with small number."""
        result = cpu_intensive_task(1)
        assert result == 1

    def test_cpu_intensive_zero(self):
        """Test CPU intensive task with zero."""
        result = cpu_intensive_task(0)
        assert result == 0
