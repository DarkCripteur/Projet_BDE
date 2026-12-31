"""Reglages des tests : une base temporaire en memoire, jamais celle de Neon."""

from .settings import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
