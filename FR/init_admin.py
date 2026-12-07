"""Create default superuser admin / admin123.

Run:  python manage.py shell -c "exec(open('init_admin.py', encoding='utf-8').read())"
Or:   python init_admin.py
"""
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fr_project.settings.development")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402

U = get_user_model()
username = "admin"
password = "admin123"

if U.objects.filter(username=username).exists():
    print(f"user {username} already exists, skipped.")
else:
    U.objects.create_superuser(username=username, password=password, email="")
    print(f"created superuser {username}, initial password {password}; change it after login.")
