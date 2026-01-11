# Django Free-Threading Research

Research project for testing Django with Python 3.14t free-threading (PEP 703).

## Overview

This project provides a comprehensive test suite to verify Django's compatibility with Python's free-threaded build (no GIL). It tests all major Django building blocks under concurrent execution to identify potential race conditions and verify true parallelism.

## Features Tested

- **Models/ORM**: CRUD operations, transactions, `get_or_create`, bulk operations, relationships
- **Views**: Function-based views, class-based views, async views
- **Forms**: Form validation, cleaning, slug generation
- **Middleware**: Request timing, thread info injection
- **Templates**: Rendering under concurrency
- **Authentication**: django-allauth integration, sessions
- **Caching**: Valkey (Redis fork) cache backend
- **Signals**: Signal handlers under concurrent execution
- **Celery**: Task queue integration with Django

## Requirements

- Python 3.14t (free-threaded build)
- Docker (for testcontainers)
- uv (Python package manager)

## Installation

```bash
# Clone the repository
git clone https://github.com/oliverhaas/django-freethreading-research.git
cd django-freethreading-research

# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Python 3.14t
uv python install 3.14t

# Install dependencies
uv sync --group dev --group test --group playwright --group benchmark

# Install Playwright browsers (for E2E tests)
uv run playwright install chromium
```

## Verify Free-Threading is Enabled

```bash
# Check GIL status
uv run python -c "import sys; print(f'GIL enabled: {sys._is_gil_enabled()}')"

# Should output: GIL enabled: False
```

## Running Tests

### All Tests
```bash
uv run pytest
```

### By Category
```bash
# Unit tests (fast, no containers)
uv run pytest tests/unit -v

# Integration tests (requires Docker for containers)
uv run pytest tests/integration -v

# Free-threading verification tests
uv run pytest tests/freethreading -v

# E2E tests (requires Playwright)
uv run pytest tests/e2e -v
```

### Parallel Execution
```bash
# Run tests in parallel
uv run pytest -n auto
```

## Free-Threading Verification

The `tests/freethreading/` directory contains tests specifically designed to verify free-threading is working:

### CPU Utilization Test
Verifies that multiple threads can utilize >150% CPU (more than one core):

```python
# tests/freethreading/test_cpu_utilization.py
def test_multi_thread_cpu_utilization():
    # Runs CPU-intensive work in 4 threads
    # Expects >150% CPU usage with free-threading
```

### Parallel Speedup Test
Verifies that parallel execution is faster than sequential:

```python
def test_fibonacci_parallel_speedup():
    # Compares sequential vs parallel Fibonacci computation
    # Expects >1.5x speedup with 4 threads
```

### Race Condition Detection
Tests for race conditions that may occur with free-threading:

```python
def test_counter_race_condition():
    # Demonstrates race condition with non-atomic increment

def test_atomic_counter_no_race():
    # Verifies atomic operations prevent races
```

## Project Structure

```
django-freethreading-research/
├── src/
│   ├── django_ft_research/      # Django project
│   │   ├── settings/
│   │   ├── celery.py
│   │   └── urls.py
│   └── core/                    # Main app
│       ├── models.py            # Counter model for race testing
│       ├── views.py             # Sync and async views
│       ├── tasks.py             # Celery tasks
│       └── middleware.py        # Thread info middleware
├── tests/
│   ├── unit/                    # Fast isolated tests
│   ├── integration/             # Tests with real DB/cache
│   ├── freethreading/           # Free-threading verification
│   └── e2e/                     # Playwright browser tests
├── pyproject.toml
└── README.md
```

## Key Models

### Counter (Race Condition Testing)
```python
class Counter(models.Model):
    name = models.CharField(max_length=100, unique=True)
    value = models.PositiveIntegerField(default=0)

    def increment(self):
        """Non-atomic increment (race condition prone)."""
        self.value += 1
        self.save()

    def atomic_increment(self):
        """Atomic increment using F expressions."""
        Counter.objects.filter(pk=self.pk).update(value=F("value") + 1)
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `/health/` | Health check with GIL status |
| `/api/async/` | Async view for concurrency testing |
| `/api/counter/<id>/increment/` | Non-atomic counter increment |
| `/api/counter/<id>/atomic-increment/` | Atomic counter increment |

## Development

### Linting
```bash
uv run ruff check
uv run ruff format
```

### Type Checking
```bash
uv run ty check
```

### Pre-commit Hooks
```bash
uv run pre-commit install
uv run pre-commit run --all-files
```

## CI/CD

GitHub Actions workflow runs:
1. **Lint**: ruff check, ruff format, ty check
2. **Unit Tests**: Fast tests without containers
3. **Integration Tests**: Tests with PostgreSQL and Valkey containers
4. **Free-Threading Tests**: Verification of true parallelism
5. **E2E Tests**: Playwright browser tests

## Known Issues / Research Areas

1. **psycopg compatibility**: Monitor psycopg3 for full free-threading support
2. **Celery workers**: Thread-based workers may need special consideration
3. **Template rendering**: Verify thread safety of custom template tags
4. **Signal handlers**: Test concurrent signal execution

## Contributing

This is a research project. Contributions are welcome, especially:
- Additional test cases for edge conditions
- Performance benchmarks
- Documentation of free-threading issues found

## License

MIT
