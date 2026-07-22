"""Canonical trim extraction for market segmentation."""
from __future__ import annotations

import re

from rapidfuzz import fuzz, process

from uae_cars_index.normalise.knowledge_base import get_trim_aliases

_SEPARATOR_RE = re.compile(r"[^a-z0-9؀-ۿ]+")
_FUZZY_TRIM_THRESHOLD = 87


def _normalise_text(value: str | None) -> str:
    if value is None:
        return ""
    return _SEPARATOR_RE.sub(" ", value.casefold()).strip()


def _contains_phrase(tokens: list[str], phrase_tokens: list[str]) -> bool:
    if not phrase_tokens or len(phrase_tokens) > len(tokens):
        return False
    size = len(phrase_tokens)
    return any(
        tokens[index:index + size] == phrase_tokens
        for index in range(len(tokens) - size + 1)
    )


def _alias_candidates(make: str, model: str) -> list[tuple[str, str]]:
    aliases = get_trim_aliases(make, model)
    candidates = {alias: trim for alias, trim in aliases.items()}
    for trim in aliases.values():
        candidates.setdefault(trim, trim)
    return [
        (_normalise_text(alias), trim)
        for alias, trim in candidates.items()
        if _normalise_text(alias)
    ]


def _candidate_ngrams(tokens: list[str], max_size: int = 3) -> list[str]:
    ngrams: list[str] = []
    for size in range(1, min(max_size, len(tokens)) + 1):
        for start in range(0, len(tokens) - size + 1):
            ngrams.append(" ".join(tokens[start:start + size]))
    return ngrams


def _fuzzy_trim_match(value: str, make: str, model: str) -> str | None:
    candidates = _alias_candidates(make, model)
    # Fuzzy matching is useful for trims such as "titanum" -> "Titanium",
    # but two-letter aliases like LE/SE are too collision-prone in titles.
    choices = {
        alias: trim
        for alias, trim in candidates
        if len(alias.replace(" ", "")) >= 3
    }
    if not choices:
        return None
    match = process.extractOne(
        value,
        list(choices.keys()),
        scorer=fuzz.WRatio,
        score_cutoff=_FUZZY_TRIM_THRESHOLD,
    )
    if match is None:
        return None
    return choices[match[0]]


def normalise_trim(value: str | None, make: str, model: str) -> str | None:
    """Return a canonical trim when ``value`` is a known trim alias."""
    candidates = _alias_candidates(make, model)
    if not candidates:
        return None
    clean_value = _normalise_text(value)
    exact = dict(candidates).get(clean_value)
    if exact:
        return exact

    value_tokens = clean_value.split()
    candidate_tokens = sorted(
        ((alias.split(), trim) for alias, trim in candidates),
        key=lambda item: len(item[0]),
        reverse=True,
    )
    for alias_tokens, trim in candidate_tokens:
        if len(alias_tokens) < 2:
            continue
        if _contains_phrase(value_tokens, alias_tokens):
            return trim
    for ngram in _candidate_ngrams(value_tokens):
        match = _fuzzy_trim_match(ngram, make, model)
        if match:
            return match
    for alias_tokens, trim in candidate_tokens:
        if len(alias_tokens) != 1:
            continue
        if _contains_phrase(value_tokens, alias_tokens):
            return trim
    return None


def trim_match_values(value: str | None, make: str, model: str) -> list[str]:
    """Return known stored values that should match a canonical trim segment."""
    if value is None:
        return []
    canonical = normalise_trim(value, make, model) or value.strip()
    if not canonical:
        return []

    values = [canonical]
    for alias, trim in _alias_candidates(make, model):
        if trim == canonical:
            values.append(alias)

    seen: set[str] = set()
    result: list[str] = []
    for item in values:
        clean = item.strip()
        key = _normalise_text(clean)
        if clean and key not in seen:
            result.append(clean)
            seen.add(key)
    return result


def canonical_trim(value: str | None, make: str, model: str) -> str | None:
    """Return the canonical trim, falling back to stripped text for unknown trims."""
    if value is None:
        return None
    return normalise_trim(value, make, model) or value.strip() or None


def detect_trim(title: str | None, make: str, model: str) -> str | None:
    """Detect a canonical trim from a listing title.

    Matching is token-based to avoid short trim aliases such as ``SE`` matching
    inside unrelated words like "used".
    """
    candidates = _alias_candidates(make, model)
    if not candidates:
        return None

    title_tokens = _normalise_text(title).split()
    candidates = sorted(
        ((alias.split(), trim) for alias, trim in candidates),
        key=lambda item: len(item[0]),
        reverse=True,
    )
    for alias_tokens, trim in candidates:
        if _contains_phrase(title_tokens, alias_tokens):
            return trim
    for ngram in _candidate_ngrams(title_tokens):
        match = _fuzzy_trim_match(ngram, make, model)
        if match:
            return match
    return None
