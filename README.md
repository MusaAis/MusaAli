# Musa Ali (Musa Ais): portfolio

Source code for [musaali.vercel.app](https://musaali.vercel.app), the portfolio of Musa Ali, a full-stack developer building autonomous AI agents and Web3 payments.

## How it works

- `build.py` (Python and Jinja2) turns the content in `data/` into static pages in `dist/`, plus `sitemap.xml`, `feed.xml` (RSS for Writing) and `404.html`.
- Content is plain JSON: `data/projects`, `data/posts` (Markdown bodies), `data/skills`, `data/experience`, `data/bring`, `data/recognition`, `data/certs`, `data/cv.json` and `data/site.json`.
- `/admin/` is a private content editor ([Sveltia CMS](https://github.com/sveltia/sveltia-cms)). It commits changes to this repository with a GitHub access token, so it does nothing without one.
- The CV is generated, not hand-edited. `scripts/build_cv.py` writes `static/cv.pdf` from the same data as the `/resume/` page, so the two cannot disagree.
- A nightly GitHub Action (`.github/workflows/stats.yml`) refreshes live project stats, the GitHub activity graph and the CV.
- Vercel runs `python build.py` on every push and serves `dist/`, with the security headers and caching rules from `vercel.json`.

## Run locally

```bash
pip install -r requirements.txt
python build.py              # builds the site into dist/
python build.py --drafts     # also builds unpublished posts
python -m http.server 8000 -d dist
```

## Tests and generated files

```bash
pip install -r requirements-dev.txt
python -m pytest -q              # offline tests; CI runs them on every push
python scripts/build_cv.py       # regenerate static/cv.pdf
python scripts/build_assets.py   # regenerate favicon, apple-touch icon and the social preview image
```

## Nightly job setup (GitHub, Settings > Secrets and variables > Actions)

| Name | Kind | Purpose |
|---|---|---|
| `AGORAFX_API` | variable | Base URL of the AgoraFX API |
| `KUDIARC_API` | variable, optional | Base URL of KudiArc (defaults to `https://kudiarc.xyz`) |
| `GH_STATS_TOKEN` | secret | Personal access token with the `read:user` scope. It lets the activity graph match your profile, including private contributions if you enable "Private contributions" on your profile. Without it the job falls back to public data. |

Each source refreshes independently. If one fails, it keeps its last values and "as of" date, and the run shows a warning. `scripts/check_fresh.py` runs last and turns the workflow red if any source is more than 3 days old, so GitHub emails you.

## Folder map

| Path | Purpose |
|---|---|
| `build.py` | Page templates and the build |
| `data/` | All site content (edited through `/admin/` or by hand) |
| `static/` | Styles, scripts, fonts, images, CV, admin editor |
| `scripts/` | Shared data code, CV and image generators, nightly updaters |
| `scripts/fonts/` | Inter (OFL), converted to TTF so the PDF can embed it |
| `tests/` | Offline tests for the build and the scripts |
| `.github/workflows/` | CI and the nightly refresh job |

## Notes

- Text, photos and the CV are copyright Musa Ali.
