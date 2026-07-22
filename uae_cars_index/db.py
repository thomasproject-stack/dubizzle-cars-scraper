"""SQLite store for the cars index.

Design: `listings` is upserted to current state, `snapshots` is an append-only
price log (deduplicated on no-change), `runs` is an audit log.
Unknown = None — never fabricate a value.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from uae_cars_index import canonical

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    external_id   TEXT PRIMARY KEY,      -- 'dubizzle:' + listing uuid
    listing_ref   TEXT,                      -- human ref 'category/id' from details
    url           TEXT NOT NULL,
    title         TEXT,
    make          TEXT, model TEXT, trim TEXT, variant TEXT,
    year          INTEGER,
    mileage_km    INTEGER,
    -- specs (ranges like '200 - 299 HP' stay TEXT verbatim; ADR-0002 no fabrication)
    body_type     TEXT, regional_specs TEXT, target_market TEXT,
    fuel_type     TEXT, transmission TEXT,
    steering_side TEXT, seating_capacity TEXT, doors TEXT,
    n_cylinders   TEXT, engine_cc TEXT, horsepower TEXT,
    colour        TEXT, interior_colour TEXT, warranty TEXT,
    battery_kwh   TEXT, ev_range_km TEXT, charging_time TEXT,
    feat_comfort  TEXT, feat_exterior TEXT, feat_safety TEXT, feat_entertainment TEXT,
    price_aed     INTEGER,
    pre_discount_price_aed INTEGER,
    discount_pct  REAL,
    price_type    INTEGER,
    emirate       TEXT, city TEXT, neighbourhood TEXT,
    seller_type   TEXT, seller_account_type TEXT, agent_name TEXT,
    auto_agent_id INTEGER, user_id INTEGER,
    has_phone     INTEGER, has_whatsapp INTEGER, has_sms INTEGER,
    car_condition TEXT, stock_level TEXT, is_reserved INTEGER,
    is_premium    INTEGER, is_highlighted INTEGER,
    has_vin       INTEGER, has_video INTEGER, has_360 INTEGER,
    n_photos      INTEGER, photo_url TEXT,
    listing_created_at TEXT, listing_added_at TEXT,
    description   TEXT,
    category      TEXT,
    status        TEXT NOT NULL DEFAULT 'active',  -- active / gone
    first_seen    TEXT NOT NULL,
    last_seen     TEXT NOT NULL,
    raw_json      TEXT
);
CREATE TABLE IF NOT EXISTS snapshots (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT NOT NULL,
    price_aed   INTEGER NOT NULL,
    scraped_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snap_eid_time ON snapshots(external_id, scraped_at);
CREATE TABLE IF NOT EXISTS runs (
    run_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at    TEXT NOT NULL, finished_at TEXT,
    source        TEXT,
    requests      INTEGER DEFAULT 0,
    hits_raw      INTEGER DEFAULT 0,
    hits_unique   INTEGER DEFAULT 0,
    expected      INTEGER DEFAULT 0,
    coverage_pct  REAL,
    new_count     INTEGER DEFAULT 0,
    changed_count INTEGER DEFAULT 0,
    gone_count    INTEGER DEFAULT 0,
    errors        INTEGER DEFAULT 0,
    note          TEXT
);
"""

# Columns added after the first schema ships get appended here so pre-existing
# DBs migrate forward on connect (CREATE TABLE IF NOT EXISTS won't add columns).
# Additive only — any dead columns stay physically in old DBs and are ignored
# (dropping them would mean rebuilding the whole table). _migrate skips any
# column that already exists, so this is idempotent.
_MIGRATIONS: dict[str, list[tuple[str, str]]] = {
    "listings": [
        ("listing_ref", "TEXT"),
        ("regional_specs", "TEXT"), ("target_market", "TEXT"),
        ("steering_side", "TEXT"), ("seating_capacity", "TEXT"), ("doors", "TEXT"),
        ("n_cylinders", "TEXT"), ("engine_cc", "TEXT"), ("horsepower", "TEXT"),
        ("interior_colour", "TEXT"), ("warranty", "TEXT"),
        ("battery_kwh", "TEXT"), ("ev_range_km", "TEXT"), ("charging_time", "TEXT"),
        ("feat_comfort", "TEXT"), ("feat_exterior", "TEXT"),
        ("feat_safety", "TEXT"), ("feat_entertainment", "TEXT"),
        ("price_type", "INTEGER"),
        ("city", "TEXT"),
        ("seller_account_type", "TEXT"), ("agent_name", "TEXT"),
        ("auto_agent_id", "INTEGER"), ("user_id", "INTEGER"),
        ("has_whatsapp", "INTEGER"), ("has_sms", "INTEGER"),
        ("stock_level", "TEXT"), ("is_reserved", "INTEGER"),
        ("is_premium", "INTEGER"), ("is_highlighted", "INTEGER"),
        ("has_vin", "INTEGER"), ("has_video", "INTEGER"), ("has_360", "INTEGER"),
        ("photo_url", "TEXT"),
        ("listing_created_at", "TEXT"), ("listing_added_at", "TEXT"),
    ],
}

# status/first_seen/last_seen are managed by the upsert itself.
_LISTING_COLS = canonical.FIELDS


def _migrate(conn) -> None:
    for table, cols in _MIGRATIONS.items():
        existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        for name, decl in cols:
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect(path: str):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        _migrate(conn)
        yield conn
        conn.commit()
    finally:
        conn.close()


def upsert_listing(conn, row: dict) -> str:
    """Insert or update by external_id. Returns 'new' | 'changed' | 'same'.
    'changed' means the price moved vs the stored current price."""
    now = _now()
    cur = conn.execute("SELECT price_aed FROM listings WHERE external_id=?", (row["external_id"],))
    existing = cur.fetchone()
    if existing is None:
        placeholders = ",".join("?" for _ in _LISTING_COLS)
        conn.execute(
            f"INSERT INTO listings ({','.join(_LISTING_COLS)},status,first_seen,last_seen) "
            f"VALUES ({placeholders},'active',?,?)",
            [row.get(c) for c in _LISTING_COLS] + [now, now],
        )
        return "new"
    set_cols = [c for c in _LISTING_COLS if c != "external_id"]
    set_clause = ",".join(f"{c}=?" for c in set_cols)
    conn.execute(
        f"UPDATE listings SET {set_clause},status='active',last_seen=? WHERE external_id=?",
        [row.get(c) for c in set_cols] + [now, row["external_id"]],
    )
    old_price = existing["price_aed"]
    new_price = row.get("price_aed")
    if old_price is not None and new_price is not None and old_price != new_price:
        return "changed"
    return "same"


def insert_snapshot(conn, external_id: str, price_aed: int | None) -> bool:
    """Append a price snapshot, deduplicated: skip if equal to the last one.
    Returns True if a row was inserted. Missing price -> no snapshot (n/a)."""
    if price_aed is None:
        return False
    cur = conn.execute(
        "SELECT price_aed FROM snapshots WHERE external_id=? ORDER BY scraped_at DESC, id DESC LIMIT 1",
        (external_id,),
    )
    last = cur.fetchone()
    if last is not None and last["price_aed"] == price_aed:
        return False
    conn.execute(
        "INSERT INTO snapshots (external_id, price_aed, scraped_at) VALUES (?,?,?)",
        (external_id, price_aed, _now()),
    )
    return True


def mark_gone(conn, seen_ids) -> int:
    """Flip currently-active listings NOT seen in this run to status='gone'.

    With an empty seen set this marks EVERY active listing gone — callers must
    guard (run.py only calls this when the coverage guard passes)."""
    seen = list(seen_ids)
    if not seen:
        cur = conn.execute("UPDATE listings SET status='gone' WHERE status='active'")
        return cur.rowcount
    placeholders = ",".join("?" for _ in seen)
    cur = conn.execute(
        f"UPDATE listings SET status='gone' WHERE status='active' "
        f"AND external_id NOT IN ({placeholders})",
        seen,
    )
    return cur.rowcount


def start_run(conn, source: str) -> int:
    cur = conn.execute("INSERT INTO runs (started_at, source) VALUES (?,?)", (_now(), source))
    return int(cur.lastrowid)


def finish_run(conn, run_id: int, **counts) -> None:
    fields = ["requests", "hits_raw", "hits_unique", "expected", "coverage_pct",
              "new_count", "changed_count", "gone_count", "errors", "note"]
    set_clause = ",".join(f"{f}=?" for f in fields)
    conn.execute(
        f"UPDATE runs SET finished_at=?,{set_clause} WHERE run_id=?",
        [_now()] + [counts.get(f) for f in fields] + [run_id],
    )
