from django.apps import AppConfig


class CommentsConfig(AppConfig):
    """Visitor comments and questions on posts and projects, moderated before they show."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "comments"
    verbose_name = "Comments"
