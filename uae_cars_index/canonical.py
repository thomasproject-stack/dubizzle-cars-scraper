"""Canonical listing row shared by every source (spec §5). Unknown = None.

Order matters: it is the column order of the daily 'Listings' tab. Fields are
grouped (identity / vehicle / specs / EV / equipment / price / location /
seller / market signals). Every field must be derivable from a hit's raw_json
alone so backfill stays possible (ADR-0002).
"""
from __future__ import annotations

FIELDS = [
    # --- identity ---
    "external_id", "listing_ref", "url", "title",
    # --- vehicle: make / model ---
    "make", "model", "trim", "variant", "year", "mileage_km",
    # --- vehicle: specs ---
    "body_type", "regional_specs", "target_market", "fuel_type", "transmission",
    "steering_side", "seating_capacity", "doors", "n_cylinders", "engine_cc",
    "horsepower", "colour", "interior_colour", "warranty",
    # --- EV (sparse) ---
    "battery_kwh", "ev_range_km", "charging_time",
    # --- equipment (full lists, joined with '; ') ---
    "feat_comfort", "feat_exterior", "feat_safety", "feat_entertainment",
    # --- price ---
    "price_aed", "pre_discount_price_aed", "discount_pct", "price_type",
    # --- location ---
    "emirate", "city", "neighbourhood",
    # --- seller ---
    "seller_type", "seller_account_type", "agent_name", "auto_agent_id", "user_id",
    "has_phone", "has_whatsapp", "has_sms",
    # --- listing meta / market signals ---
    "car_condition", "stock_level", "is_reserved", "is_premium", "is_highlighted",
    "has_vin", "has_video", "has_360", "n_photos", "photo_url",
    "listing_created_at", "listing_added_at",
    # --- free text (dormant browser enrichment only) ---
    "description",
    "category",
    "raw_json",
]
REQUIRED = ("external_id", "url")


def validate(row: dict) -> dict:
    missing = [k for k in REQUIRED if not row.get(k)]
    if missing:
        raise ValueError(f"canonical row missing required {missing}")
    unknown = set(row) - set(FIELDS)
    if unknown:
        raise ValueError(f"canonical row has unknown fields {sorted(unknown)}")
    return row
