"""Django Free-Threading Research project."""
# Import celery app so it's loaded when Django starts
from django_ft_research.celery import app as celery_app

__all__ = ["celery_app"]
