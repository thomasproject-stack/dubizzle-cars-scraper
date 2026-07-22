# ADR-0001 — Egress via the direct Algolia backend (public search key); browser/JSON-LD path kept dormant

Status: Accepted.

## Context

The Dubizzle HTML front-end sits behind an aggressive anti-bot layer (Imperva/
Incapsula). Requests from a datacenter IP are blocked outright (you get the
anti-bot challenge page, not the listing). An HTML-scraping approach therefore
only works from a residential IP and cannot run reliably always-on from a server.

However, the site serves its listings from a **public Algolia backend**
(`<app-id>-dsn.algolia.net`) — a host separate from `dubizzle.com`, outside the
anti-bot layer, and reachable from anywhere. Proven live: the used-cars index
holds ~37–43k listings and returns up to ~80 fields per hit, up to 1000 hits per
request, with plain HTTP calls and no browser.

## Decision

**Primary egress = direct Algolia calls** (`POST /1/indexes/<index>/query`, App-Id
+ public search key). The complete catalogue is collected by recursively splitting
the hierarchical category facet (`category_v2.slug_paths`: make → model →
year/price) so every bucket stays under Algolia's 1000-hit window.

The browser path (JSON-LD / `__NEXT_DATA__` listing-page parser) becomes a
**dormant fallback**, activated only if the Algolia key is rotated (HTTP 403).

## Invariants

- No backend fabricates data: a blocked/unavailable page or key returns nothing,
  **never an invented value**; unknown = `null`.
- The sweep guarantees its **coverage**: `Σ(hits) ≈ nbHits` at the root, logged;
  an indivisible bucket that still exceeds 1000 raises an alert — **never a silent
  truncation**.
- The Algolia key lives in `.env`, never hard-coded in the repo; on a 403 the
  client attempts to re-extract it from the site's JS bundle before falling back.
- `mark_gone` never runs in bulk when a run's coverage is abnormally low
  (anti-catalogue-wipe guard).
- Never silently fall back to the bare datacenter IP (fully blocked by the
  anti-bot layer).

## Consequences if violated

- Reverting to the HTML/browser-only path → the pipeline stalls the moment the
  residential egress is unavailable.
- Hard-coding the Algolia key → silent breakage on the first rotation, with no
  recovery path.
- Skipping the coverage guard → the index is silently missing listings.
- Marking listings "gone" on a low-coverage run → the catalogue is wiped by a
  single egress hiccup.

## References

- `uae_cars_index/sources/dubizzle/algolia.py`, `walk.py` (primary path);
  `detail.py` (dormant JSON-LD fallback parser).
