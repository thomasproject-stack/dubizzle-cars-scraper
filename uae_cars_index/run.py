"""Orchestrator: sweep -> sqlite. CLI entrypoint.

Coverage guard (ADR-0001): mark_gone only runs when coverage >= COVERAGE_FLOOR
and no bucket was truncated — a bad sweep must never erase the catalogue.
"""
from __future__ import annotations

import argparse
import csv
import logging
import os
from datetime import datetime, timezone

from uae_cars_index import canonical, config, db
from uae_cars_index.sources.dubizzle.algolia import AlgoliaClient
from uae_cars_index.sources.dubizzle.source import DubizzleAlgoliaSource

log = logging.getLogger("uae_cars_index.run")

COVERAGE_FLOOR = 90.0
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def export_csv(db_path: str, csv_path: str) -> int:
    """Dump active listings to CSV (stdlib only, no heavy deps)."""
    os.makedirs(os.path.dirname(os.path.abspath(csv_path)) or ".", exist_ok=True)
    with db.connect(db_path) as conn:
        cols = [c[0] for c in conn.execute("SELECT * FROM listings LIMIT 0").description]
        rows = conn.execute(
            "SELECT * FROM listings WHERE status = 'active' ORDER BY external_id"
        ).fetchall()
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(cols)
        for row in rows:
            writer.writerow([row[c] for c in cols])
    return len(rows)


def run_once(source, *, db_path: str) -> int:
    counts = {"new": 0, "changed": 0, "same": 0}
    seen: set[str] = set()
    with db.connect(db_path) as conn:
        run_id = db.start_run(conn, source.name)
        for row in source.iter_listings():
            canonical.validate(row)
            eid = row["external_id"]
            if eid in seen:
                continue
            seen.add(eid)
            counts[db.upsert_listing(conn, row)] += 1
            db.insert_snapshot(conn, eid, row["price_aed"])
        stats = source.stats
        coverage = stats.coverage_pct
        guard_ok = bool(seen) and coverage >= COVERAGE_FLOOR and not stats.truncated
        gone = db.mark_gone(conn, seen) if guard_ok else 0
        note = "ok" if guard_ok else (
            f"guard: coverage={coverage}% truncated={stats.truncated[:3]}"
            f" seen={len(seen)} -> mark_gone SKIPPED")
        requests = getattr(getattr(source, "_client", None), "requests_made", 0)
        db.finish_run(conn, run_id, requests=requests,
                      hits_raw=stats.raw_collected, hits_unique=len(stats.unique_ids),
                      expected=stats.expected_root, coverage_pct=coverage,
                      new_count=counts["new"], changed_count=counts["changed"],
                      gone_count=gone, errors=source.skipped, note=note)

    day = datetime.now(timezone.utc).date().isoformat()
    summary = (f"{day} — {len(seen)} active listings seen "
               f"({counts['new']} new, {counts['changed']} price changes, "
               f"{gone} gone), coverage {coverage}%."
               + ("" if guard_ok else " WARNING: coverage guard tripped,"
                                      " 'gone' statuses NOT updated."))
    log.info(summary)
    print(summary)
    if not guard_ok:
        log.error("coverage guard tripped: %s", note)
        return 1
    return 0


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # one INFO line per request otherwise
    ap = argparse.ArgumentParser(prog="uae-cars-index")
    ap.add_argument("--all", action="store_true", help="run a full sweep into the DB")
    ap.add_argument("--db", default=os.path.join(DATA_DIR, "uae_cars.db"))
    ap.add_argument("--export-csv", metavar="PATH",
                    help="dump active listings to a CSV file")
    args = ap.parse_args(argv)
    if not args.all and not args.export_csv:
        ap.error("nothing to do: pass --all and/or --export-csv PATH")

    rc = 0
    if args.all:
        cfg = config.load()
        client = AlgoliaClient(cfg["ALGOLIA_APP_ID"], cfg["ALGOLIA_API_KEY"])
        try:
            source = DubizzleAlgoliaSource(client)
            rc = run_once(source, db_path=args.db)
        finally:
            client.close()
    if args.export_csv:
        n = export_csv(args.db, args.export_csv)
        print(f"wrote {n} active listings -> {args.export_csv}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
