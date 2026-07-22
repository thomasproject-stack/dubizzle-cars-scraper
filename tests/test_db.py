from uae_cars_index import canonical, db


def _row(eid="dubizzle:u1", price=50000, **over):
    row = {f: None for f in canonical.FIELDS}
    row.update({"external_id": eid, "url": f"https://dubai.dubizzle.com/{eid}",
                "title": "Toyota Corolla 2020", "make": "Toyota", "model": "Corolla",
                "year": 2020, "price_aed": price, "car_condition": "old",
                "has_phone": 1})
    row.update(over)
    return row


def test_upsert_new_then_same_then_changed(tmp_path):
    p = str(tmp_path / "t.db")
    with db.connect(p) as conn:
        assert db.upsert_listing(conn, _row()) == "new"
        assert db.upsert_listing(conn, _row()) == "same"
        assert db.upsert_listing(conn, _row(price=48000)) == "changed"
        got = conn.execute("SELECT price_aed, status, variant FROM listings").fetchone()
        assert got["price_aed"] == 48000 and got["status"] == "active"


def test_new_columns_roundtrip(tmp_path):
    p = str(tmp_path / "t.db")
    with db.connect(p) as conn:
        db.upsert_listing(conn, _row(variant="GLS", pre_discount_price_aed=55000,
                                     discount_pct=9.1, neighbourhood="Al Qusais",
                                     regional_specs="GCC Specs", user_id=1000001,
                                     has_whatsapp=1, listing_created_at="2026-07-02"))
        got = conn.execute(
            "SELECT variant, pre_discount_price_aed, discount_pct, neighbourhood,"
            " regional_specs, user_id, has_whatsapp, listing_created_at"
            " FROM listings").fetchone()
        assert tuple(got) == ("GLS", 55000, 9.1, "Al Qusais",
                              "GCC Specs", 1000001, 1, "2026-07-02")


def test_snapshot_dedup_and_none_price(tmp_path):
    p = str(tmp_path / "t.db")
    with db.connect(p) as conn:
        db.upsert_listing(conn, _row())
        assert db.insert_snapshot(conn, "dubizzle:u1", 50000) is True
        assert db.insert_snapshot(conn, "dubizzle:u1", 50000) is False
        assert db.insert_snapshot(conn, "dubizzle:u1", 48000) is True
        assert db.insert_snapshot(conn, "dubizzle:u1", None) is False
        assert conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 2


def test_mark_gone_only_unseen(tmp_path):
    p = str(tmp_path / "t.db")
    with db.connect(p) as conn:
        db.upsert_listing(conn, _row("dubizzle:u1"))
        db.upsert_listing(conn, _row("dubizzle:u2"))
        assert db.mark_gone(conn, ["dubizzle:u1"]) == 1
        rows = {r["external_id"]: r["status"] for r in conn.execute(
            "SELECT external_id, status FROM listings")}
        assert rows == {"dubizzle:u1": "active", "dubizzle:u2": "gone"}


def test_runs_audit(tmp_path):
    p = str(tmp_path / "t.db")
    with db.connect(p) as conn:
        rid = db.start_run(conn, "dubizzle-algolia")
        db.finish_run(conn, rid, requests=40, hits_raw=100, hits_unique=98, expected=100,
                      coverage_pct=100.0, new_count=98, changed_count=0, gone_count=2,
                      errors=0, note="ok")
        got = conn.execute("SELECT source, coverage_pct, note, finished_at FROM runs").fetchone()
        assert got["source"] == "dubizzle-algolia" and got["coverage_pct"] == 100.0
        assert got["note"] == "ok" and got["finished_at"] is not None
