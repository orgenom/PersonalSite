# Agent Instructions

Whenever generating changes, always make sure to edit README to incorporate them. Prefer including them in sections that have already been made instead of creating new ones.
Use Python 3.11, Django 4.2; keep Docker port 9000.
Prefer external JS in core/static, no inline scripts.
Run python manage.py test before finishing a task; mention failures.
Keep changes minimal and focused; don’t rename files unless asked.
If touching Docker, run collectstatic and update README.
Use type hinting and docstrings to document functions and classes
Use the local .venv by running source on the activate file.
Do not make changes that you weren't asked to do, unless it enhances the thing you were asked to do.
Make sure to separate different sections of code with #region comments.