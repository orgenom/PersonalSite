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

4. Navigate to <http://127.0.0.1:8000/> to see the Hello World page highlighting component-driven sections.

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

- **Class-based views** – `core.views.HomePageView` renders the landing page, prepares context, and now hydrates scrollable project/blog components from the database.
- **Template inheritance and static assets** – `templates/base.html` defines the overall layout, now including GitHub, LinkedIn, and Email icons in the hero sourced from `core/static/core/svg/` and displayed as standalone links, while `core/templates/core/home.html` extends it, composes component partials for project/blog cards and modals, pulls in `core/static/core/css/base.css` and `core/static/core/js/home.js`, and benefits from flexbox-based spacing that keeps the footer anchored to the bottom on short pages.
- **Data-backed components** – `core.models.Project`/`Blog` pair with `ProjectListItem`/`BlogListItem` to drive reusable list-item and modal templates, giving the home page component-style sections without a JavaScript framework.
- **Custom modal templates** – Each project/blog modal falls back to `core/templates/core/projects|blogs/default_modal.html`, but you can override the markup per item by dropping a template named after its slug (for example, `core/templates/core/projects/my-project.html`).
- **Custom context processor** – `core.context_processors.site_identity` injects shared site metadata into every template.
- **Binary responses** – `core.views.resume_pdf` streams a generated PDF so the navigation can offer a downloadable resume without storing a static file.
- **Automated tests** – `core/tests/test_home_page.py` exercises the HTML view, PDF endpoint, and the component-driven project/blog data flow.

Feel free to extend the project by adding models, more pages, or integrating additional Django apps.

### Customizing modal content

1. Identify the slug for the `Project` or `Blog` entry (for example, `personal-site`).
2. Create a template at `core/templates/core/projects/<slug>.html` or `core/templates/core/blogs/<slug>.html`.
3. Structure the file however you like; the template receives `project` or `blog` in the context and sits inside the shared modal wrapper from `core/templates/core/components/`. Keep an element with `id="project-{{ project.slug }}-title"` (or the blog equivalent) so the dialog's `aria-labelledby` remains valid.

If no slug-specific template exists, Django automatically falls back to the defaults in `core/templates/core/projects/default_modal.html` and `core/templates/core/blogs/default_modal.html`, so you can roll out overrides incrementally.
