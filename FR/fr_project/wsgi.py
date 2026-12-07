"""WSGI 入口。"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fr_project.settings.development")

application = get_wsgi_application()
