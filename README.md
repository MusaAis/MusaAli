# Musa Ali (Musa Ais): portfolio

Source code for [musaali.vercel.app](https://musaali.vercel.app), the portfolio of Musa Ali, a full-stack developer building autonomous AI agents and Web3 payments.

## How it works

- `build.py` (Python and Jinja2) turns the content in `data/` into static pages in `dist/`.
- Content is plain JSON: `data/projects`, `data/posts` (Markdown bodies), `data/skills`, `data/experience`, `data/bring`, `data/recognition`, `data/certs`, and `data/site.json`.
- `/admin/` is a private content editor ([Sveltia CMS](https://github.com/sveltia/sveltia-cms)). It commits changes to this repository with a GitHub access token, so it does nothing without one.
- A nightly GitHub Action (`.github/workflows/stats.yml`) refreshes live project stats and public GitHub activity.
- Vercel runs `python build.py` on every push and serves `dist/`.

## Run locally

```bash
pip install -r requirements.txt
python build.py              # builds the site into dist/
python build.py --drafts     # also builds unpublished posts
python -m http.server 8000 -d dist
```

## Folder map

| Path | Purpose |
|---|---|
| `build.py` | Page templates and the build |
| `data/` | All site content (edited through `/admin/` or by hand) |
| `static/` | Styles, scripts, fonts, images, CV, admin editor |
| `scripts/` | Nightly stats and GitHub activity updaters |
| `.github/workflows/` | The nightly refresh job |

## Notes

- Text, photos and the CV are copyright Musa Ali.
