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

I tuned and tested the filter on comments from the Jigsaw toxic comment dataset with `python manage.py evaluate_dataset`. Thresholds and rule wording were tuned on one sample of 1,000 labelled comments (400 clean, 600 abusive). The results below are from a second, separate 1,000 that was never used for tuning (`--seed 7 --exclude` the first run's results):

| Measure | Result |
| --- | --- |
| Actually clean comments published / held / rejected | 95.8% / 4.2% / 0%\* |
| Abusive comments published | 8.5%\* |
| Held or rejected comments that were abusive | 97.2%\* |
| Severe toxic comments stopped | 100% |
| Threats stopped | 100% |
| Insults stopped | 98.5% |
| Identity hate stopped | 98.3% |
| Obscene comments stopped | 95.8% |
| Time per Gemini check | about 0.25 s (0.34 s at p95) |

\* The dataset labels 400 of the comments clean, but I read the 31 of those the filter stopped and 15 are not: insults ("ignorant buffoon"), threats ("I reduce you to dust"), profanity and spam. Against the remaining 385 actually clean comments, 369 were published, 16 were held for review and none were rejected. Counting those 15 as abusive also gives the corrected abusive-published rate (52 of 615) and the share of held or rejected comments that were abusive (563 of 579). Measured against the dataset's own labels, the three starred figures are 92.2% / 5.8% / 2.0%, 8.7% and 94.6%. The 369 published comments were not re-read, so any mislabelled abuse among them is counted as clean.

"Stopped" means held or rejected, not published. Most actually clean comments that get held are heated Wikipedia talk-page arguments. Tuning stopped once two rounds in a row gained less than a point of clean comments published. Going further trades directly against abuse: publishing 95% of the dataset's clean-labelled comments would let about 12% of abusive ones through. The dataset is not in this repo; a copy is on Hugging Face as `tasksource/jigsaw_toxicity`.

## Deploy

`python scripts/remote.py` deploys the current branch to the server over SSH, writes the Recent Log from git history and rebuilds the Docker container (`compose.yaml`, port 9000). Add `--push` to push first and `--env` to upload `.env`. Run `python scripts/remote.py --help` for the other commands.

## License

The code is [MIT](LICENSE). Written content (`content/`), personal images (`core/static/core/images/`) and the Code Atlas files (`static/atlases/`) are all rights reserved. See [LICENSE](LICENSE) for details.
