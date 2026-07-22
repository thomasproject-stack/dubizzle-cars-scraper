"""Parsers for year, price (AED), and mileage (km) from raw listing text."""
from __future__ import annotations

import re
from datetime import datetime

_CURRENT_YEAR = datetime.now().year


def _arabic_to_western(text: str) -> str:
    # Eastern Arabic-Indic digits U+0660–U+0669
    result = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    # Arabic thousands/decimal separators (U+066B, U+066C, U+060C, U+066D)
    result = result.replace("٬", ",").replace("٫", ".").replace("،", ",").replace("٬", ",").replace("٫", ".")
    return result


def _parse_int(raw: str) -> int | None:
    """Strip formatting from a number string and return int."""
    raw = _arabic_to_western(raw).replace(",", "").replace(".", "").replace("+", "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


_YEAR_RE = re.compile(r"\b(1[9][5-9]\d|20[0-2]\d)\b")


def parse_year(text: str) -> int | None:
    """Extract a 4-digit year in range [1990, current_year+1]."""
    text = _arabic_to_western(text)
    for m in _YEAR_RE.finditer(text):
        y = int(m.group(1))
        if 1990 <= y <= _CURRENT_YEAR + 1:
            return y
    return None


def parse_price_aed(text: str) -> int | None:
    """Extract price in AED — handles AED prefix/suffix, k, Arabic-Indic digits."""
    text_w = _arabic_to_western(text)

    # Pattern: prefix "AED" or suffix "AED"
    aed = re.search(
        r"(?:AED\s*|Price:\s*AED\s*)([\d,]+(?:\.\d+)?)\s*([Kk])?|"
        r"([\d,]+(?:\.\d+)?)\s*([Kk])?\s*AED",
        text_w, re.IGNORECASE,
    )
    if aed:
        num_str = aed.group(1) or aed.group(3)
        k = aed.group(2) or aed.group(4)
        val = _parse_int(num_str)
        if val is not None:
            return val * 1000 if k else val

    # Arabic: "٨٥٬٠٠٠ درهم" or "درهم ٨٥٠٠٠"
    arabic = re.search(r"([\d,]+)\s*درهم|درهم\s*([\d,]+)", text_w)
    if arabic:
        num_str = arabic.group(1) or arabic.group(2)
        val = _parse_int(num_str)
        if val is not None and val > 0:
            return val

    # Standalone k pattern "45K AED" or "45k"
    k_only = re.search(r"\b(\d+(?:\.\d+)?)\s*[Kk]\b", text_w)
    if k_only and "km" not in text_w.lower() and "كم" not in text:
        try:
            return int(float(k_only.group(1)) * 1000)
        except ValueError:
            pass

    return None


_SAR_SYMBOL_RE = re.compile(
    r"(?:SAR|SR|ر\.\s*س\.?|ر\.\s*ي|ريال)\s*([\d,]+(?:\.\d+)?)\s*([Kk])?|"
    r"([\d,]+(?:\.\d+)?)\s*([Kk])?\s*(?:SAR|SR|ر\.\s*س\.?|ر\.\s*ي|ريال)",
    re.IGNORECASE,
)


def parse_price_sar(text: str) -> int | None:
    """Extract price in SAR — handles SAR/SR prefix/suffix, k, Arabic riyal symbols, Arabic-Indic digits."""
    text_w = _arabic_to_western(text)

    m = _SAR_SYMBOL_RE.search(text_w)
    if m:
        num_str = m.group(1) or m.group(3)
        k = m.group(2) or m.group(4)
        val = _parse_int(num_str)
        if val is not None:
            return val * 1000 if k else val

    return None


def parse_price(text: str) -> tuple[int, str] | None:
    """Return (amount, currency) where currency is 'AED' or 'SAR'. AED first."""
    aed = parse_price_aed(text)
    if aed is not None:
        return (aed, "AED")
    sar = parse_price_sar(text)
    if sar is not None:
        return (sar, "SAR")
    return None


def parse_km(text: str) -> int | None:
    """Extract mileage in km — handles Arabic-Indic digits, k suffix, + signs."""
    text_w = _arabic_to_western(text)

    # Match number (with optional commas and trailing +) followed by optional K then km/كم
    m = re.search(
        r"([\d,]+\+?)\s*([Kk])?\s*(?:km|KM|كم|kilometers?)",
        text_w, re.IGNORECASE,
    )
    if m:
        num_str = m.group(1)
        k = m.group(2)
        val = _parse_int(num_str)
        if val is not None:
            return val * 1000 if k else val

    return None
