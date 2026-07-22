"""Map a raw Algolia hit to the canonical row. Unknown = None, never invented.

Field mapping validated against captured live hits (fixtures/algolia_hits.json).
external_id uses hit['uuid'] — a stable 32-char hex per listing, so re-runs stay
idempotent and price history is keyed consistently.

Every canonical field is derived from a hit's kept keys, so re-running this on a
stored raw_json backfills a pre-existing row. Description and the real VIN are the
only sale-page fields Algolia does NOT serve: they stay None / has_vin-only unless
the dormant detail.py browser path is activated.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

_SELLER_MAP = {"DL": "dealer", "DS": "dealer", "OW": "private"}

# Dropped from raw_json (~23KB of 31KB per hit, measured live 2026-07-11):
# presentation/navigation blobs that carry no listing data — photo counts are
# canonical (n_photos), the main photo is kept (photo), and every field we
# surface below lives in a KEPT key so backfill from raw_json stays exact.
_RAW_JSON_DROP = frozenset({
    "_highlightResult", "seo_links", "details_v2", "lookup_attributes",
    "photo_thumbnails", "photo_mains", "photos", "places", "vas",
})


def _lang(v, lang: str = "en"):
    if isinstance(v, dict):
        return v.get(lang) or v.get("ar") or None
    return v or None


def _detail(hit: dict, label: str):
    """A `details[label].en.value`. Lists (equipment) are joined with '; '."""
    entry = ((hit.get("details") or {}).get(label) or {}).get("en") or {}
    value = entry.get("value")
    if isinstance(value, list):
        value = "; ".join(str(x) for x in value)
    return value if value not in ("", None) else None


def _pos_int(v):
    """Positive int or None — 0 means 'not provided' for prices/years."""
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def _num(v):
    """Plain int or None — 0 is a legitimate value (e.g. 0 km)."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _flag(v) -> int:
    return 1 if v else 0


def _ts_date(v) -> str | None:
    """Unix seconds -> ISO date (YYYY-MM-DD, UTC). None on 0/garbage."""
    n = _pos_int(v)
    if n is None:
        return None
    try:
        return datetime.fromtimestamp(n, tz=timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def normalise_hit(hit: dict) -> dict | None:
    uid = hit.get("uuid") or hit.get("id")
    if uid in (None, ""):
        return None
    url = _lang(hit.get("absolute_url")) or hit.get("permalink")
    if not url:
        return None
    cat = hit.get("category") or {}
    cat_en = cat.get("en") or []
    slugs = cat.get("slug") or []
    loc = (hit.get("location_list") or {}).get("en") or []
    trim = (hit.get("motors_trim") or {}).get("name") or _detail(hit, "Trim")
    disc = hit.get("discount_percentage")
    raw = {k: v for k, v in hit.items() if k not in _RAW_JSON_DROP}
    return {
        # --- identity ---
        "external_id": f"dubizzle:{uid}",
        "listing_ref": _detail(hit, "Vehicle Reference"),
        "url": url,
        "title": _lang(hit.get("name")),
        # --- vehicle: make / model ---
        "make": _detail(hit, "Make") or (cat_en[1] if len(cat_en) > 1 else None),
        "model": _detail(hit, "Model") or (cat_en[2] if len(cat_en) > 2 else None),
        "trim": trim or None,
        "variant": (hit.get("motors_variant") or {}).get("name") or None,
        "year": _pos_int(hit.get("year")) or _pos_int(_detail(hit, "Year")),
        "mileage_km": _num(hit.get("kilometers")),
        # --- vehicle: specs ---
        "body_type": _detail(hit, "Body Type"),
        "regional_specs": _detail(hit, "Regional Specs"),
        "target_market": _detail(hit, "Target Market"),
        "fuel_type": _detail(hit, "Fuel Type"),
        "transmission": _detail(hit, "Transmission Type"),
        "steering_side": _detail(hit, "Steering Side"),
        "seating_capacity": _detail(hit, "Seating Capacity"),
        "doors": _detail(hit, "Doors"),
        "n_cylinders": _detail(hit, "No. of Cylinders"),
        "engine_cc": _detail(hit, "Engine Capacity (cc)"),
        "horsepower": _detail(hit, "Horsepower"),
        "colour": _detail(hit, "Exterior Color"),
        "interior_colour": _detail(hit, "Interior Color"),
        "warranty": _detail(hit, "Warranty"),
        # --- EV (sparse) ---
        "battery_kwh": _detail(hit, "Battery capacity (kWh)"),
        "ev_range_km": _detail(hit, "Range"),
        "charging_time": _detail(hit, "Charging time"),
        # --- equipment (full lists) ---
        "feat_comfort": _detail(hit, "Comfort & Convenience"),
        "feat_exterior": _detail(hit, "Exterior"),
        "feat_safety": _detail(hit, "Driver Assistance & Safety"),
        "feat_entertainment": _detail(hit, "Entertainment & Technology"),
        # --- price ---
        "price_aed": _pos_int(hit.get("price")),
        "pre_discount_price_aed": _pos_int(hit.get("pre_discount_price")),
        "discount_pct": float(disc) if disc else None,
        "price_type": _num(hit.get("price_type")),
        # --- location ---
        "emirate": loc[1] if len(loc) > 1 else None,
        "city": loc[2] if len(loc) > 2 else None,
        "neighbourhood": _lang(hit.get("neighbourhood")),
        # --- seller ---
        "seller_type": _SELLER_MAP.get(hit.get("seller_type")),
        "seller_account_type": hit.get("seller_account_type") or None,
        "agent_name": _detail(hit, "Agent"),
        "auto_agent_id": _pos_int(hit.get("auto_agent_id")),
        "user_id": _pos_int(hit.get("user_id")),
        "has_phone": _flag(hit.get("has_phone_number")),
        "has_whatsapp": _flag(hit.get("has_whatsapp_number")),
        "has_sms": _flag(hit.get("has_sms_number")),
        # --- listing meta / market signals ---
        "car_condition": hit.get("car_condition") or None,
        "stock_level": hit.get("stock_level") or None,
        "is_reserved": _flag(hit.get("is_reserved")),
        "is_premium": _flag(hit.get("is_premium")),
        "is_highlighted": _flag(hit.get("highlighted_ad")),
        "has_vin": _flag(hit.get("has_vin")),
        "has_video": _flag(hit.get("has_video_url")),
        "has_360": _flag(hit.get("has_view360")),
        "n_photos": _num(hit.get("photos_count")),
        "photo_url": hit.get("photo") or None,
        "listing_created_at": _ts_date(hit.get("created_at")),
        "listing_added_at": _ts_date(hit.get("added")),
        # --- free text (dormant enrichment only) ---
        "description": None,  # not served by Algolia; dormant detail.py enrichment only
        "category": slugs[0] if slugs else None,
        "raw_json": json.dumps(raw, ensure_ascii=False, default=str),
    }
