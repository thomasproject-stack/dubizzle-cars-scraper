import json
from pathlib import Path

from uae_cars_index import canonical
from uae_cars_index.sources.dubizzle.normalise import normalise_hit

HITS = json.loads((Path(__file__).parent.parent / "fixtures" / "algolia_hits.json").read_text())


def test_golden_pajero_hit():
    row = normalise_hit(HITS[0])
    assert canonical.validate(row)
    raw_json = row.pop("raw_json")
    # exact-match every canonical field except raw_json (ADR-0002 full exposure)
    assert row == {
        "external_id": "dubizzle:00000000000000000000000000000001",
        "listing_ref": "1492/900000001",
        "url": ("https://dubai.dubizzle.com/motors/used-cars/mitsubishi/pajero/2026/7/2/"
                "mitsubishi-pajero-gls-38l-v6-mivec-4wd-gcc-2-952---"
                "00000000000000000000000000000001/"),
        "title": ("Mitsubishi Pajero GLS 3.8L V6 MIVEC 4WD, GCC Specs, Original Paint, "
                  "Perfect Condition, 2 Keys"),
        "make": "Mitsubishi", "model": "Pajero", "trim": "GLS", "variant": None,
        "year": 2020, "mileage_km": 12100,
        "body_type": "SUV", "regional_specs": "GCC Specs",
        "target_market": "UAE (can be exported)",
        "fuel_type": "Petrol", "transmission": "Automatic Transmission",
        "steering_side": "Left Hand", "seating_capacity": "7 Seater", "doors": "4 door",
        "n_cylinders": "6", "engine_cc": "3500 - 3999 cc", "horsepower": "200 - 299 HP",
        "colour": "Silver", "interior_colour": "Black", "warranty": "No",
        "battery_kwh": None, "ev_range_km": None, "charging_time": None,
        "feat_comfort": row["feat_comfort"], "feat_exterior": row["feat_exterior"],
        "feat_safety": row["feat_safety"], "feat_entertainment": row["feat_entertainment"],
        "price_aed": 67000, "pre_discount_price_aed": None, "discount_pct": None,
        "price_type": 1,
        "emirate": "Dubai", "city": "Al Qusais", "neighbourhood": "Al Qusais",
        "seller_type": "private", "seller_account_type": "IN", "agent_name": None,
        "auto_agent_id": 101, "user_id": 1000001,
        "has_phone": 1, "has_whatsapp": 1, "has_sms": 1,
        "car_condition": "old", "stock_level": "out_of_stock",
        "is_reserved": 0, "is_premium": 1, "is_highlighted": 0,
        "has_vin": 0, "has_video": 0, "has_360": 0,
        "n_photos": 19, "photo_url": row["photo_url"],
        "listing_created_at": "2026-07-02", "listing_added_at": "2026-07-11",
        "description": None, "category": "used-cars",
    }
    # the GCC regional-specs field is populated, and equipment lists are joined
    assert row["regional_specs"] == "GCC Specs"
    assert "; " in row["feat_safety"] and "Anti-Lock Brakes (ABS)" in row["feat_safety"]
    assert "00000000000000000000000000000001" in raw_json
    assert "_highlightResult" not in raw_json
    # bulky presentation/navigation blobs are stripped (~23KB of 31KB per hit),
    # real data (details, prices, location) is kept
    for heavy in ("seo_links", "details_v2", "lookup_attributes", "photo_thumbnails"):
        assert f'"{heavy}"' not in raw_json
    assert '"details"' in raw_json and '"location_list"' in raw_json


def test_second_hit_dealer_mapping():
    row = normalise_hit(HITS[1])
    assert row["external_id"] == "dubizzle:00000000000000000000000000000002"
    assert row["seller_type"] == "dealer"        # raw 'DL'
    assert row["price_aed"] == 227999
    assert row["year"] == 2026 and row["mileage_km"] == 5


def test_hit_without_uuid_or_url_is_skipped():
    assert normalise_hit({"price": 5}) is None
    assert normalise_hit({"uuid": "u", "absolute_url": {}, "permalink": None}) is None


def test_zero_price_and_empty_strings_become_none():
    row = normalise_hit({"uuid": "u2", "permalink": "https://dubizzle.com/s/x",
                         "price": 0, "stock_level": "", "car_condition": "",
                         "seller_type": "XX"})
    assert row["price_aed"] is None
    assert row["stock_level"] is None
    assert row["car_condition"] is None
    assert row["seller_type"] is None            # unknown code never guessed
    # a spec absent from the hit stays None, never fabricated (ADR-0001/0002)
    assert row["regional_specs"] is None and row["listing_created_at"] is None
    assert row["has_whatsapp"] == 0


def test_source_yields_canonical_rows_and_counts_skips():
    from uae_cars_index.sources.dubizzle.source import DubizzleAlgoliaSource

    class OneBucketClient:
        def query(self, filters, *, page=0, hits_per_page=1000, facets=None,
                  max_values_per_facet=1000):
            if facets:
                return {"facets": {}}
            if hits_per_page == 0:
                return {"nbHits": 2}
            return {"hits": [HITS[0], {"price": 1}], "nbPages": 1} if page == 0 \
                else {"hits": [], "nbPages": 1}

    src = DubizzleAlgoliaSource(OneBucketClient())
    rows = list(src.iter_listings())
    assert len(rows) == 1 and rows[0]["make"] == "Mitsubishi"
    assert src.skipped == 1
    assert src.stats.raw_collected == 2
