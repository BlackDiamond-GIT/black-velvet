"""Site-level phone constants re-exported for use in middleware and migrations.

The numbers themselves live in black_velvet/settings/base.py (STUDIOS tuple).
This module exposes the values middleware and migrations need without importing
Django's full settings stack in module-level code.
"""
from django.conf import settings

STUDIOS = settings.STUDIOS
ALLOWED_NATIONALS = settings.ALLOWED_NATIONALS
FIRST_NATIONAL = settings.FIRST_NATIONAL
