"""Development settings."""
from django_ft_research.settings.base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]  # noqa: S104

# Use console email backend in development
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
