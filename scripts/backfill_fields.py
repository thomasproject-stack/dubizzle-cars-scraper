"""One-time backfill of the ADR-0002 columns from stored raw_json.

Every new canonical field is derivable from a hit's kept keys, and raw_json holds
those keys, so re-running normalise_hit on each row reconstructs the full row —
no re-scrape. We refresh every canonical column except the identity key and
raw_json itself; first_seen / last_seen / status / snapshots are untouched, so
price history is preserved.

Usage: venv/bin/python -m scripts.backfill_fields [--db PATH] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os

from uae_cars_index import canonical, db
from uae_cars_index.sources.dubizzle.normalise import normalise_hit

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# refresh everything except the primary key and the source blob
_SET_COLS = [c for c in canonical.FIELDS if c not in ("external_id", "raw_json")]


def backfill(db_path: str, *, dry_run: bool = False) -> dict:
    stats = {"rows": 0, "updated": 0, "unparseable": 0}
    set_clause = ",".join(f"{c}=?" for c in _SET_COLS)
    with db.connect(db_path) as conn:          # connect() runs the additive migration
        ids = [r[0] for r in conn.execute("SELECT external_id FROM listings")]
        for eid in ids:
            stats["rows"] += 1
            raw = conn.execute("SELECT raw_json FROM listings WHERE external_id=?",
                               (eid,)).fetchone()[0]
            if not raw:
                stats["unparseable"] += 1
                continue
            try:
                hit = json.loads(raw)
                row = normalise_hit(hit)
            except (json.JSONDecodeError, TypeError):
                row = None
            if row is None:
                stats["unparseable"] += 1
                continue
            if not dry_run:
                conn.execute(f"UPDATE listings SET {set_clause} WHERE external_id=?",
                             [row.get(c) for c in _SET_COLS] + [eid])
            stats["updated"] += 1
    return stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="backfill_fields")
    ap.add_argument("--db", default=os.path.join(DATA_DIR, "uae_cars.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    stats = backfill(args.db, dry_run=args.dry_run)
    print(f"backfill {'(dry-run) ' if args.dry_run else ''}on {args.db}: {stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
