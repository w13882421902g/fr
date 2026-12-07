"""ASGI 入口（本项目用不到，保留标准骨架）。"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simpleface.settings")

application = get_asgi_application()