"""Celery configuration for Django Free-Threading Research."""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_ft_research.settings.development")

app = Celery("django_ft_research")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task for testing Celery setup."""
    print(f"Request: {self.request!r}")
