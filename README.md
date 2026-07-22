# dubizzle-cars-scraper

A resilient scraper that builds a daily index of used-car listings from Dubizzle
(the UAE's largest classifieds marketplace). It collects the **full active
catalogue** — tens of thousands of listings — into a local SQLite database, with
a coverage guard that refuses to corrupt the catalogue on a bad run.

> Scraping + normalisation only. Reporting/analytics layers are intentionally
> out of scope — the output is a clean SQLite DB (and optional CSV) you can point
> any BI tool at.

## Why it's interesting

Dubizzle's HTML front-end is behind an aggressive anti-bot layer, so naive
HTML scraping from a datacenter IP gets blocked instantly. Instead, this project
talks to the site's **public Algolia search backend** — the same API the website's
own JavaScript uses — which lives on a separate host, is reachable from anywhere,
and returns ~80 structured fields per listing in clean JSON. No headless browser,
no proxies. See [`docs/adr/0001-egress-algolia-direct.md`](docs/adr/0001-egress-algolia-direct.md).

### Highlights

- **Complete-coverage sweep.** Algolia caps any single query at 1000 hits, so the
  crawler recursively splits the category facet tree (make → model → year/price)
  until every bucket fits under the cap, and accounts for `Σ(hits) ≈ nbHits` so it
  can *prove* it saw the whole catalogue.
- **Coverage guard.** Listings that disappear from a sweep are marked "gone" — but
  only when coverage is healthy and no bucket was truncated, so a partial/failed
  sweep can never wipe the index.
- **Rich normalisation.** Fuzzy make/model/trim canonicalisation (handles typos,
  Arabic numerals, inconsistent spellings), a private-vs-dealer seller classifier,
  and per-listing price-history snapshots.
- **Dormant JSON-LD fallback.** A full listing-page parser (schema.org `ItemPage`
  + legacy Next.js `__NEXT_DATA__`) is kept as a fallback egress path if the
  Algolia key ever rotates.
- **Honest by construction.** Unknown fields are stored as `null`, never guessed
  or fabricated.

## Architecture

```
uae_cars_index/
├── sources/dubizzle/     # the scraper: Algolia client, recursive facet walk,
│                         # category-card + JSON-LD detail parsers
├── normalise/            # make / model / trim canonicalisation, dedup,
│                         # seller classifier, field extraction
├── canonical.py          # the canonical row contract + validation
├── db.py                 # SQLite store (listings / snapshots / runs) w/ forward migrations
└── run.py                # orchestrator: sweep → DB (coverage guard) + CSV export
```

## Usage

```bash
python -m venv venv && . venv/bin/activate
pip install -e ".[dev]"

# provide the marketplace's public Algolia search credentials (see .env.example)
cp .env.example .env    # then fill in ALGOLIA_APP_ID / ALGOLIA_API_KEY

# run a full sweep into ./data/uae_cars.db
python -m uae_cars_index.run --all

# export the current active listings to CSV
python -m uae_cars_index.run --export-csv listings.csv
```

The Algolia app id + search key are the marketplace's own **public** front-end
credentials (visible in any browser's network tab) and are rotatable; they live
in `.env` (git-ignored) and are never committed.

## Tests

```bash
pytest
```

Tests run fully offline against captured fixtures in `fixtures/` (Algolia hits,
category pages, and listing pages). The fixtures are **scrubbed** — all
seller/account identifiers are synthetic and no personal data is included.

## Notes

- Python 3.12+. Dependencies: `httpx`, `selectolax`, `rapidfuzz`.
- The Python package is named `uae_cars_index` (UAE used-car index).
- For educational / portfolio purposes. Respect the target site's Terms of Service
  and `robots.txt`, and rate-limit responsibly.

## License

MIT — see [LICENSE](LICENSE).
