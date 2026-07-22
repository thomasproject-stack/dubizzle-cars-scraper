"""Duplicate listing detection by attribute matching."""
from __future__ import annotations

import re

from uae_cars_index.normalise.make import normalise_make
from uae_cars_index.normalise.model import normalise_model

_SEPARATOR_RE = re.compile(r"[^a-z0-9]+")


def find_duplicates(listings: list[dict[str, object]]) -> list[tuple[str, str]]:
    """
    Identify duplicate listings.

    Returns ``(id_a, id_b)`` pairs where both listings are likely the same
    vehicle. Missing fields never raise: ``None`` matches only ``None``.
    """
    pairs: list[tuple[str, str]] = []
    for i in range(len(listings)):
        for j in range(i + 1, len(listings)):
            a, b = listings[i], listings[j]
            id_a = a.get("id")
            id_b = b.get("id")
            if id_a is None or id_b is None or id_a == id_b:
                continue
            if _are_duplicates(a, b):
                pairs.append((str(id_a), str(id_b)))
    return pairs


def _values_match(a: object, b: object) -> bool:
    """None matches only None; otherwise values must be equal."""
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return bool(a == b)


def _are_duplicates(a: dict[str, object], b: dict[str, object]) -> bool:
    if not _values_match(_listing_make(a), _listing_make(b)):
        return False
    if not _values_match(_listing_model(a), _listing_model(b)):
        return False
    if not _values_match(_normalise_year(a.get("year")), _normalise_year(b.get("year"))):
        return False
    if not _values_match(_normalise_text(a.get("region")), _normalise_text(b.get("region"))):
        return False
    if not _values_match(_normalise_text(a.get("emirate")), _normalise_text(b.get("emirate"))):
        return False
    if not _price_within_5_percent(a.get("price_aed"), b.get("price_aed")):
        return False
    return _mileage_within_5000(a.get("mileage"), b.get("mileage"))


def _listing_make(listing: dict[str, object]) -> str | None:
    make = listing.get("make")
    text = _normalise_text(make)
    if text is None:
        return None

    return normalise_make(str(make)) or text


def _listing_model(listing: dict[str, object]) -> str | None:
    model = listing.get("model")
    text = _normalise_text(model)
    if text is None:
        return None

    make = _listing_make(listing)
    if make is not None:
        canonical = normalise_model(str(model), make)
        if canonical is not None:
            return canonical

    return text


def _normalise_text(value: object) -> str | None:
    if value is None:
        return None

    text = _SEPARATOR_RE.sub(" ", str(value).casefold()).strip()
    return text or None


def _normalise_year(value: object) -> int | str | None:
    if value is None:
        return None

    if isinstance(value, bool):
        return _normalise_text(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, float):
        return _normalise_text(value)
    if not isinstance(value, str):
        return _normalise_text(value)

    try:
        return int(value)
    except (TypeError, ValueError):
        return _normalise_text(value)


def _number(value: object) -> float | None:
    if value is None:
        return None

    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if not isinstance(value, str):
        return None

    try:
        return float(value.replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _price_within_5_percent(a: object, b: object) -> bool:
    price_a = _number(a)
    price_b = _number(b)
    if price_a is None or price_b is None:
        return price_a is None and price_b is None

    if price_a == price_b:
        return True

    baseline = max(abs(price_a), abs(price_b))
    if baseline == 0:
        return False

    return abs(price_a - price_b) <= baseline * 0.05


def _mileage_within_5000(a: object, b: object) -> bool:
    mileage_a = _number(a)
    mileage_b = _number(b)
    if mileage_a is None or mileage_b is None:
        return mileage_a is None and mileage_b is None

    return abs(mileage_a - mileage_b) <= 5000
