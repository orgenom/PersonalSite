# Agent Instructions


Use Python 3.11, Django 4.2; keep Docker port 9000.
Prefer external JS in core/static, no inline scripts.
Run python manage.py test before finishing a task; mention failures.
Keep changes minimal and focused; don’t rename files unless asked.
If touching Docker, run collectstatic and update README.
Use type hinting and docstrings to document functions and classes
Use the local .venv by running source on the activate file.
Do not make changes that you weren't asked to do, unless it enhances the thing you were asked to do.
Make sure to separate different sections of code with #region comments.
Do not create or update README.
If your changes change what a function does, make sure to change comments to reflect the difference.
Before making changes, determine whether the context has changed since the last change of code by AI. If it has, make sure that tests and comments are updated to reflect changes in functionality.