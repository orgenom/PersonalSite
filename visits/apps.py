from django.apps import AppConfig


class VisitsConfig(AppConfig):
    """Cookie-free page view counts per day, page and source (where the visitor came from)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "visits"
    verbose_name = "Visits"
