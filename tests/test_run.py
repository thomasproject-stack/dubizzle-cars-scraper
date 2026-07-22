from uae_cars_index import db, run
from uae_cars_index.sources.dubizzle.walk import SweepStats
from tests.test_db import _row


class FakeSource:
    name = "fake"

    def __init__(self, rows, coverage=100.0, truncated=()):
        self._rows = rows
        self.skipped = 0
        n = len(rows)
        self.stats = SweepStats(expected_root=max(n, 1), expected_buckets=n,
                                raw_collected=0, n_buckets=1,
                                truncated=list(truncated))
        if coverage != 100.0:
            # force a low coverage: pretend expected was much larger
            self.stats.expected_root = max(int(n * 100 / coverage), 1) if n else 100

    def iter_listings(self):
        for r in self._rows:
            self.stats.raw_collected += 1
            self.stats.unique_ids.add(r["external_id"])
            yield r


def _prep_stale(db_path):
    """Seed one stale active listing (with snapshot) the sweep will no longer see."""
    with db.connect(db_path) as conn:
        db.upsert_listing(conn, _row("dubizzle:stale", price=10000))
        db.insert_snapshot(conn, "dubizzle:stale", 10000)


def test_run_once_happy_path_marks_gone(tmp_path):
    p = str(tmp_path / "t.db")
    _prep_stale(p)
    rows = [_row("dubizzle:a", price=50000), _row("dubizzle:b", price=60000)]
    rc = run.run_once(FakeSource(rows), db_path=p)
    assert rc == 0
    with db.connect(p) as conn:
        status = {r["external_id"]: r["status"] for r in
                  conn.execute("SELECT external_id, status FROM listings")}
        assert status["dubizzle:stale"] == "gone"
        assert status["dubizzle:a"] == "active"
        got = conn.execute("SELECT coverage_pct, gone_count, note FROM runs").fetchone()
        assert got["coverage_pct"] == 100.0 and got["gone_count"] == 1 and got["note"] == "ok"
        assert conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 3


def test_low_coverage_blocks_mark_gone_and_returns_1(tmp_path):
    p = str(tmp_path / "t.db")
    _prep_stale(p)
    rc = run.run_once(FakeSource([_row("dubizzle:a")], coverage=50.0), db_path=p)
    assert rc == 1
    with db.connect(p) as conn:
        assert conn.execute("SELECT status FROM listings WHERE external_id='dubizzle:stale'"
                            ).fetchone()["status"] == "active"
        note = conn.execute("SELECT note FROM runs").fetchone()["note"]
        assert "SKIPPED" in note


def test_truncated_bucket_blocks_mark_gone(tmp_path):
    p = str(tmp_path / "t.db")
    _prep_stale(p)
    rc = run.run_once(FakeSource([_row("dubizzle:a")], truncated=["x (12 > 10)"]), db_path=p)
    assert rc == 1
    with db.connect(p) as conn:
        assert conn.execute("SELECT status FROM listings WHERE external_id='dubizzle:stale'"
                            ).fetchone()["status"] == "active"


def test_duplicate_external_ids_upserted_once(tmp_path):
    p = str(tmp_path / "t.db")
    rows = [_row("dubizzle:a"), _row("dubizzle:a")]
    rc = run.run_once(FakeSource(rows), db_path=p)
    assert rc == 0
    with db.connect(p) as conn:
        assert conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 1


def test_export_csv_writes_active_only(tmp_path):
    p = str(tmp_path / "t.db")
    _prep_stale(p)
    run.run_once(FakeSource([_row("dubizzle:a", price=50000)]), db_path=p)
    csv_path = str(tmp_path / "out.csv")
    n = run.export_csv(p, csv_path)
    assert n == 1  # stale row was marked gone; only the active one is exported
    body = open(csv_path, encoding="utf-8").read()
    assert "external_id" in body and "dubizzle:a" in body and "dubizzle:stale" not in body
