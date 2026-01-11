"""Testing settings - used by pytest."""
import os

from django_ft_research.settings.base import *  # noqa: F403

DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

# Faster password hashing for tests
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Use in-memory email backend for tests
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Database configuration - uses environment variables when available (for testcontainers)
# This ensures all threads see the same database configuration
if os.environ.get("TEST_DB_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("TEST_DB_NAME", "test"),
            "USER": os.environ.get("TEST_DB_USER", "test"),
            "PASSWORD": os.environ.get("TEST_DB_PASSWORD", "test"),
            "HOST": os.environ.get("TEST_DB_HOST"),
            "PORT": os.environ.get("TEST_DB_PORT", "5432"),
            "ATOMIC_REQUESTS": False,
            "AUTOCOMMIT": True,
            "CONN_MAX_AGE": 0,
            "CONN_HEALTH_CHECKS": False,
            "TIME_ZONE": None,
            "OPTIONS": {},
            "TEST": {},
        },
    }
else:
    # Use SQLite for unit tests (no testcontainer available)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        },
    }

# Cache configuration - uses environment variables when available (for testcontainers)
if os.environ.get("TEST_VALKEY_HOST"):
    valkey_host = os.environ.get("TEST_VALKEY_HOST")
    valkey_port = os.environ.get("TEST_VALKEY_PORT", "6379")
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": f"redis://{valkey_host}:{valkey_port}/0",
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
            },
        },
    }
    # Configure Celery to use Valkey container
    CELERY_BROKER_URL = f"redis://{valkey_host}:{valkey_port}/1"
    CELERY_RESULT_BACKEND = f"redis://{valkey_host}:{valkey_port}/1"
else:
    # Use local memory cache for unit tests (no testcontainer available)
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "unique-snowflake",
        },
    }

# Celery settings for testing
CELERY_TASK_ALWAYS_EAGER = False  # We want real worker tests
CELERY_TASK_EAGER_PROPAGATES = True

# Disable WhiteNoise in tests
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}
