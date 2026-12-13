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

## Comment filtering

Every visitor comment goes through automatic checks before anyone sees it: a duplicate check, cheap local heuristics (link counts, banned words), then Google's Gemini Decisions API, which scores it against rules for spam, harassment, hate, violence, sexual content, self-harm, personal info, prompt manipulation and profanity. Each check returns allow, hold or reject, and the strictest verdict wins. Allowed comments publish at once, held ones wait for my approval in the admin, and rejected ones are never shown. If Gemini is unavailable or not configured, the comment is held. The checks are pluggable and set in `COMMENT_MODERATION` in `personal_site/settings.py`, with the code in `comments/moderation/`.

I tested the filter on 1,000 labelled comments from the Jigsaw toxic comment dataset (400 clean, 600 abusive) with `python manage.py evaluate_dataset`:

| Measure | Result |
| --- | --- |
| Abusive comments published | 7.2% |
| Clean comments published / held / rejected | 87% / 10% / 3% |
| Severe toxic comments stopped | 100% |
| Threats stopped | 100%\* |
| Identity hate stopped | 98.4%\* |
| Insults stopped | 98.8% |
| Obscene comments stopped | 96.4% |
| Time per Gemini check | about 0.3 s (0.41 s at p95) |

\* From the first run, before the profanity rule was added and the hate rule widened. All other figures are from the final run.

"Stopped" means held or rejected, not published. Most clean comments that get held or rejected are heated Wikipedia talk-page arguments that the dataset still labels clean. The dataset is not in this repo; a copy is on Hugging Face as `tasksource/jigsaw_toxicity`.

## Deploy

`python scripts/remote.py` deploys the current branch to the server over SSH, writes the Recent Log from git history and rebuilds the Docker container (`compose.yaml`, port 9000). Add `--push` to push first and `--env` to upload `.env`. Run `python scripts/remote.py --help` for the other commands.

## License

The code is [MIT](LICENSE). Written content (`content/`), personal images (`core/static/core/images/`) and the Code Atlas files (`static/atlases/`) are all rights reserved. See [LICENSE](LICENSE) for details.
