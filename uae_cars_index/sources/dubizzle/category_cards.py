"""Parsers for Dubizzle category/search result pages.

Two layouts in the wild as of 2026-04:
  - Legacy: pageProps.listings = [{"url": "..."}, ...]
  - Current (Redux wrapper): pageProps.reduxWrapperActionsGIPP contains an
    action `listings/fetchListingDataForQuery/fulfilled` whose payload.hits
    is a list of listing objects, each with an `absolute_url` field.

We try both, in order, and return the first non-empty result so the
parser keeps working as Dubizzle iterates on its frontend.

DORMANT fallback (ADR-0001): card-level harvesting, only used if the Algolia
key rotates and browser egress is revived.
"""

from __future__ import annotations

import json
import re

from selectolax.parser import HTMLParser

_LISTINGS_ACTION = "listings/fetchListingDataForQuery/fulfilled"
_ID_SUFFIX_RE = re.compile(r"---([0-9a-f]{32})")


def list_category(html: bytes) -> list[str]:
    """Extract listing URLs from a Dubizzle category/search results page.

    Returns an empty list if the Next.js payload is missing, malformed, or does
    not contain a recognisable listings array.
    """
    try:
        tree = HTMLParser(html)
        script = tree.css_first("script#__NEXT_DATA__")
        if script is None:
            return []

        data = json.loads(script.text())
        page_props = data.get("props", {}).get("pageProps", {}) or {}
    except Exception:
        return []

    legacy = _legacy_listings(page_props)
    if legacy:
        return legacy
    return _redux_listings(page_props)


def _legacy_listings(page_props: dict) -> list[str]:
    listings = page_props.get("listings")
    if not isinstance(listings, list):
        return []
    return [
        item["url"]
        for item in listings
        if isinstance(item, dict) and isinstance(item.get("url"), str)
    ]


def _redux_listings(page_props: dict) -> list[str]:
    actions = page_props.get("reduxWrapperActionsGIPP")
    if not isinstance(actions, list):
        return []
    for action in actions:
        if not isinstance(action, dict) or action.get("type") != _LISTINGS_ACTION:
            continue
        payload = action.get("payload") or {}
        hits = payload.get("hits")
        if not isinstance(hits, list):
            continue
        urls: list[str] = []
        for hit in hits:
            if not isinstance(hit, dict):
                continue
            raw = hit.get("absolute_url") or hit.get("url") or hit.get("permalink")
            url = _coerce_locale_url(raw)
            if url:
                urls.append(url)
        if urls:
            return urls
    return []


def list_category_cards(html: bytes) -> list[dict]:
    """Extract full price FACTS from a category page's listing cards.

    The Algolia hits embedded in __NEXT_DATA__ already carry make / model /
    year / mileage / price / location for all ~25 cards on the page — so one
    page fetch yields ~25 price observations with NO per-listing detail
    fetch (the 25x speed-up behind bulk harvesting). Facts only; nothing
    here is the listing's protected content (no description, photos, seller).

    Returns a list of row dicts compatible with db.upsert_listing. Cards
    missing make/model/price are skipped.
    """
    try:
        tree = HTMLParser(html)
        script = tree.css_first("script#__NEXT_DATA__")
        if script is None:
            return []
        data = json.loads(script.text())
        page_props = data.get("props", {}).get("pageProps", {}) or {}
    except Exception:
        return []

    for action in page_props.get("reduxWrapperActionsGIPP") or []:
        if not isinstance(action, dict) or action.get("type") != _LISTINGS_ACTION:
            continue
        hits = (action.get("payload") or {}).get("hits")
        if not isinstance(hits, list):
            continue
        cards = [c for c in (_hit_to_card(h) for h in hits) if c is not None]
        if cards:
            return cards
    return []


def _hit_to_card(hit) -> dict | None:
    if not isinstance(hit, dict):
        return None
    details = hit.get("details") if isinstance(hit.get("details"), dict) else {}
    make = _detail_value(details, "Make")
    model = _detail_value(details, "Model")
    price = _to_int(hit.get("price"))
    if not make or not model or price is None:
        return None

    url = _coerce_locale_url(hit.get("absolute_url") or hit.get("permalink"))
    ext_id = _external_id(url, hit)
    if ext_id is None:
        return None

    return {
        "external_id": ext_id,
        "url": url,
        "title": _coerce_locale_url(hit.get("name")),
        "make": make,
        "model": model,
        "trim": _detail_value(details, "Motors Trim") or _detail_value(details, "Trim"),
        "year": _to_int(_detail_value(details, "Year")),
        "mileage_km": _to_int(_detail_value(details, "Kilometers")),
        "price_aed": price,
        "fuel_type": _detail_value(details, "Fuel Type"),
        "transmission": _detail_value(details, "Transmission Type"),
        "body_type": _detail_value(details, "Body Type"),
        "colour": _detail_value(details, "Exterior Color"),
        "emirate": _emirate_from_location(hit.get("location_list")),
        "seller_type": _detail_value(details, "Seller Type") or _detail_value(details, "Seller type"),
    }


def _external_id(url, hit) -> str | None:
    """Stable id. Prefer the URL's ---<32hex> suffix so a card dedups with a
    detail-fetched row for the same listing; fall back to the hit uuid/id."""
    if isinstance(url, str):
        m = _ID_SUFFIX_RE.search(url)
        if m:
            return f"dubizzle:{m.group(1)}"
    for key in ("uuid", "id", "objectID"):
        v = hit.get(key)
        if v:
            return f"dubizzle:{v}"
    return None


def _detail_value(details: dict, key: str):
    """details[key].en.value — the localised structured spec value."""
    node = details.get(key)
    if not isinstance(node, dict):
        return None
    en = node.get("en")
    if isinstance(en, dict):
        val = en.get("value")
        return val if val not in ("", None) else None
    return None


def _to_int(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        digits = re.sub(r"[^\d]", "", value)
        return int(digits) if digits else None
    return None


def _emirate_from_location(location_list) -> str | None:
    """location_list.en = ["UAE", "Dubai", "Barsha Heights"] -> "Dubai"."""
    if isinstance(location_list, dict):
        en = location_list.get("en")
        if isinstance(en, list) and len(en) >= 2 and isinstance(en[1], str):
            return en[1]
    return None


def _coerce_locale_url(value) -> str | None:
    """Dubizzle now returns localised URL maps like {"en": "...", "ar": "..."}.
    Prefer English; fall back to any string value; reject anything else."""
    if isinstance(value, str) and value:
        return value
    if isinstance(value, dict):
        for key in ("en", "en-AE", "ar", "ar-AE"):
            v = value.get(key)
            if isinstance(v, str) and v:
                return v
        for v in value.values():
            if isinstance(v, str) and v:
                return v
    return None
