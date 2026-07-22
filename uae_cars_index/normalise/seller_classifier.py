"""Classify sellers as 'dealer' or 'private' based on simple heuristics."""
from __future__ import annotations

import re

DEALER_KEYWORDS = [
    "motors", "auto", "cars", "garage", "showroom", "trading", "group", "dealer",
    "center", "centre", "est.", "llc", "company", "co.", "services", "used cars",
    "الشركة", "سيارات", "معرض",
]


def _phone_without_country_code(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("971"):
        return digits[3:]
    return digits


def classify_seller(seller_name: str | None, listing_count: int, phone: str | None) -> str:
    """
    Classify a seller as 'dealer' or 'private'.

    Rules are applied in order, with the first match winning.
    """
    if listing_count >= 10:
        return "dealer"

    if phone:
        if _phone_without_country_code(phone).startswith("800"):
            return "dealer"

    if seller_name:
        name_lower = seller_name.lower()
        for keyword in DEALER_KEYWORDS:
            if keyword.lower() in name_lower:
                return "dealer"

    return "private"
