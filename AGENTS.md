# Agent Instructions

keep Docker port 9000.
Prefer external JS in core/static, no inline scripts.
Run python manage.py test before finishing a task; mention failures. Don't run if changes are minor / don't touch logic.
Keep changes minimal and focused; don’t rename files unless asked.
If touching Docker, run collectstatic and update README.
Use type hinting and docstrings to document functions and classes
Use the local .venv by running source on the activate file.
Do not make changes that you weren't asked to do, unless it enhances the thing you were asked to do.
Make sure to separate different sections of code with #region comments.
Do not create or update README.
If your changes change what a function does, make sure to change comments to reflect the difference.
Before making any changes, if there is any doubt about whether the wrong code is intentional or not, ask before proceeding.
Do not create any documentation without asking