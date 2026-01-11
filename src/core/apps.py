"""Core app configuration."""
from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Core app config."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        """Import signals when app is ready."""
        import core.signals  # noqa: F401
