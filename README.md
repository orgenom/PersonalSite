# christianmonegro.com

Source for my personal portfolio site: projects, posts, a Recent Log of site changes, and visitor comments.

**Stack:** Django 6.1, server-rendered templates with plain JS and CSS, Markdown content files, SQLite (comments and admin only), WhiteNoise, Gunicorn and Docker.

## Run it locally

Requires Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Settings come from `.env` (see `.env.example`):

| Key | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Required when `DJANGO_DEBUG=0`; the site will not start with the placeholder. Generate one with `python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`. |
| `DJANGO_DEBUG` | `1` for development, `0` in production. Drafts show only in development. |
| `GEMINI_API_KEY` | Gemini Decisions API key for the comment checker. Without it, every comment waits for admin approval. |
| `COMMENTS_AUTO_APPROVE` | `1` publishes comments that pass every check; `0` holds them all. |
| `DJANGO_ADMIN_PATH` | URL path of the Django admin. |
| `STEAM_API_KEY`, `STEAM_ID` | Optional game widgets on the About page. |

Run the tests with `python manage.py test`. Create an admin user with `python manage.py createsuperuser`.

## Posts and projects

Content is Markdown with TOML front matter between `+++` lines:

- **Posts** go in `content/posts/YYYY-MM-DD-slug.md` and need `title` and `date`.
- **Projects** go in `content/projects/slug.md` and need `title`. Optional fields include `year`, `stack`, `repo_url`, `live_url`, `order` and `atlas`.

Set `draft = true` to keep an entry off the live site. See `content/posts/2026-12-13-writing-posts.md` for an example.

## Deploy

`python scripts/remote.py` deploys the current branch to the server over SSH, writes the Recent Log from git history and rebuilds the Docker container (`compose.yaml`, port 9000). Add `--push` to push first and `--env` to upload `.env`. Run `python scripts/remote.py --help` for the other commands.

## License

The code is [MIT](LICENSE). Written content (`content/`), personal images (`core/static/core/images/`) and the Code Atlas files (`static/atlases/`) are all rights reserved. See [LICENSE](LICENSE) for details.
