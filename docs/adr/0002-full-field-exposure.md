# ADR-0002 — Full-field exposure, no fabrication, backfill-safe schema

Status: Accepted.

## Context

Each Algolia hit carries ~80 fields (specs, seller/dealer flags, location,
media flags, verification flags, prices). Early on the store kept only a handful
of "core" columns and discarded the rest. That made later questions ("how many
listings advertise a warranty?", "split private vs. dealer") impossible to answer
without re-scraping, and it created pressure to *guess* missing values from the
fields that were kept.

## Decision

- **Expose every useful field.** The canonical row maps as many hit fields as are
  reliably present; the raw hit is also stored (slimmed of presentation/navigation
  blobs) as `raw_json` so nothing is permanently lost.
- **Never fabricate.** A field absent from a hit is stored as `None` — never
  inferred, defaulted, or guessed. Ranges the source gives as text (e.g.
  `"200 - 299 HP"`) are kept verbatim as `TEXT`, not coerced to a fake number.
- **Additive, backfill-safe schema.** New columns are appended via an idempotent
  forward-migration on connect; old databases gain the columns as `NULL`. Because
  every canonical field is derived purely from a hit's kept keys, re-running the
  mapper over a stored `raw_json` backfills those columns for pre-existing rows
  without another network sweep (see `scripts/backfill_fields.py`).

## Invariants

- Unknown = `None`. No column is ever populated with an invented value.
- Dropping a column is never required: dead columns stay physically present in old
  DBs and are ignored, so migrations are always additive and reversible-by-ignore.
- `raw_json` is the source of truth for backfill: any new canonical column must be
  computable from it alone.

## Consequences if violated

- Guessing a missing spec → silently wrong data that looks authoritative.
- A non-additive schema change → old databases break on connect, or a full
  re-scrape is needed to recover history.
- Deriving a canonical field from anything other than the hit's own keys → backfill
  over stored `raw_json` produces different values than a live sweep.

## References

- `uae_cars_index/canonical.py` (row contract), `uae_cars_index/db.py` (schema +
  additive migrations), `uae_cars_index/sources/dubizzle/normalise.py` (hit → row),
  `scripts/backfill_fields.py` (raw_json backfill).
