"""WSGI config for Django Free-Threading Research project."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_ft_research.settings.development")

application = get_wsgi_application()
