#!/usr/bin/env python3
import os
import sys


def main() -> None:
    """Run administrative tasks for the Django project."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "personal_site.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Make sure it's installed and available on "
            "your PYTHONPATH environment variable. You can install it with "
            "`pip install django`."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()

