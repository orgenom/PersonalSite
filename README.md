# Personal Django Site

This repository provides a ready-to-run Django boilerplate that highlights multiple parts of the framework while keeping the implementation approachable.

## Getting started

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies (requires Django 4.x or newer):
   ```bash
   pip install "django>=4.2,<5.0"
   ```
3. Apply migrations and run the development server:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
4. Navigate to <http://127.0.0.1:8000/> to see the Hello World page with the current server time.

You can run the included tests with:
```bash
python manage.py test
```

## Docker

Build the container image:
```bash
docker build -t personal-site .
```

Run the app (serves on port 9000):
```bash
docker run --rm -p 9000:9000 personal-site
```

The container runs `gunicorn personal_site.wsgi:application` bound to `0.0.0.0:9000` and collects static files during the build. Override environment variables such as `DJANGO_SECRET_KEY` or `DJANGO_DEBUG` using `-e` flags when starting the container.

## Showcased Django features

- **Class-based views** – `core.views.HomePageView` renders the landing page and prepares context.
- **Template inheritance and static assets** – `templates/base.html` defines the overall layout, now including GitHub, LinkedIn, and Email icons in the hero sourced from `core/static/core/svg/` and displayed as standalone links, while `core/templates/core/home.html` extends it and loads dedicated CSS/JS from `core/static/core/css/base.css` and `core/static/core/js/home.js`.
- **Custom context processor** – `core.context_processors.site_identity` injects shared site metadata into every template.
- **Custom template filter** – `core.templatetags.time_extras.friendly_time` formats aware datetimes in a user-friendly way.
- **JSON endpoint** – `core.views.current_time_api` demonstrates serving API responses alongside HTML, and the home page fetches it dynamically.
- **Binary responses** – `core.views.resume_pdf` streams a generated PDF so the navigation can offer a downloadable resume without storing a static file.
- **Automated tests** – `core/tests/test_home_page.py` exercises both the HTML view and JSON endpoint.

Feel free to extend the project by adding models, more pages, or integrating additional Django apps.
