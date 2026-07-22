import json
from pathlib import Path

from uae_cars_index.normalise.fields import parse_year, parse_price_aed, parse_km
from uae_cars_index.normalise.make import normalise_make

FIX = Path(__file__).parent.parent / "fixtures"


def test_golden_parse_fields():
    cases = json.loads((FIX / "golden_parse_fields.json").read_text())
    for c in cases:
        if "year" in c:
            assert parse_year(c["input"]) == c["year"], c
        if "price" in c:
            assert parse_price_aed(c["input"]) == c["price"], c
        if "km" in c:
            assert parse_km(c["input"]) == c["km"], c


def test_normalise_make_basic():
    assert (normalise_make("2019 Toyota Camry") or "").lower() == "toyota"
    assert (normalise_make("Nissan Patrol 2018") or "").lower() == "nissan"
