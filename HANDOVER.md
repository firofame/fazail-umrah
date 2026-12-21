# Handover

Static site + dataset of hadith on the virtues of Umrah with Malayalam narration, served by GitHub Pages from `main`.

## Decisions (why)

- Plain static files (`.nojekyll`), no build server: `build_web.py` regenerates `index.html`; rebuild before pushing data changes.
- The scraper and `--validate-only` are non-destructive, so a failed scrape can't wipe the dataset.
- A one-off migration script was deleted once done.

## Rejected options

- None recorded yet. Add them here as they come up.
