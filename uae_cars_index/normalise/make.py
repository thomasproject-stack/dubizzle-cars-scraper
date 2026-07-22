"""Car make normalisation helpers."""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable
from urllib.parse import unquote_plus

from rapidfuzz import fuzz, process

MAKE_ALIASES: dict[str, str] = {
    "toyta": "Toyota",
    "toyata": "Toyota",
    "t0y0ta": "Toyota",
    "lc": "Toyota",
    "lc300": "Toyota",
    "lc 300": "Toyota",
    "lc200": "Toyota",
    "lc 200": "Toyota",
    "l c": "Toyota",
    "l c 300": "Toyota",
    "l c 200": "Toyota",
    "t o y o t a": "Toyota",
    "j300": "Toyota",
    "j 300": "Toyota",
    "j200": "Toyota",
    "j 200": "Toyota",
    "nisan": "Nissan",
    "nisssan": "Nissan",
    "n i s s a n": "Nissan",
    "ptrl": "Nissan",
    "p t r l": "Nissan",
    "mitsbishi": "Mitsubishi",
    "mitsubishi": "Mitsubishi",
    "mitsu": "Mitsubishi",
    "mitsubshi": "Mitsubishi",
    "mitsubichi": "Mitsubishi",
    "pajaro": "Mitsubishi",
    "pajero": "Mitsubishi",
    "hondaa": "Honda",
    "h o n d a": "Honda",
    "hunda": "Honda",
    "hundai": "Hyundai",
    "hyndai": "Hyundai",
    "chev": "Chevrolet",
    "chevy": "Chevrolet",
    "cheverolet": "Chevrolet",
    "chevroelt": "Chevrolet",
    "merc": "Mercedes-Benz",
    "merc benz": "Mercedes-Benz",
    "mercedes benz": "Mercedes-Benz",
    "mercedesbenz": "Mercedes-Benz",
    "mercedes-benz": "Mercedes-Benz",
    "mercedez benz": "Mercedes-Benz",
    "mersedes": "Mercedes-Benz",
    "marsidis": "Mercedes-Benz",
    "merceds": "Mercedes-Benz",
    "mercedes": "Mercedes-Benz",
    "benz": "Mercedes-Benz",
    "mb": "Mercedes-Benz",
    "m b": "Mercedes-Benz",
    "bmw": "BMW",
    "b m w": "BMW",
    "beemer": "BMW",
    "bimmer": "BMW",
    "vw": "Volkswagen",
    "v w": "Volkswagen",
    "volks wagen": "Volkswagen",
    "volkswagon": "Volkswagen",
    "volkwagen": "Volkswagen",
    "infinti": "Infiniti",
    "infinty": "Infiniti",
    "lexis": "Lexus",
    "leksus": "Lexus",
    "range rover": "Land Rover",
    "rangerover": "Land Rover",
    "range sport": "Land Rover",
    "landrover": "Land Rover",
    "land cruiser": "Toyota",
    "landcruiser": "Toyota",
    "prado": "Toyota",
    "camry": "Toyota",
    "corolla": "Toyota",
    "yaris": "Toyota",
    "hilux": "Toyota",
    "fj cruiser": "Toyota",
    "f150": "Ford",
    "f 150": "Ford",
    "f o r d": "Ford",
    "k i a": "Kia",
    "k a": "Kia",
    "patrol": "Nissan",
    "altima": "Nissan",
    "sunny": "Nissan",
    "x trail": "Nissan",
    "l200": "Mitsubishi",
    "eclipse cross": "Mitsubishi",
    "civic": "Honda",
    "accord": "Honda",
    "pilot": "Honda",
    "hrv": "Honda",
    "tahoe": "Chevrolet",
    "suburban": "Chevrolet",
    "trailblazer": "Chevrolet",
    "silverado": "Chevrolet",
    "mustang": "Ford",
    "explorer": "Ford",
    "expedition": "Ford",
    "bronco": "Ford",
    "seltos": "Kia",
    "telluride": "Kia",
    "palisade": "Hyundai",
    "ioniq": "Hyundai",
    "gle": "Mercedes-Benz",
    "gle450": "Mercedes-Benz",
    "x5": "BMW",
    "wrangler": "Jeep",
    "grand cherokee": "Jeep",
    "challenger": "Dodge",
    "escalade": "Cadillac",
    "yukon": "GMC",
    "defender": "Land Rover",
    "discovery": "Land Rover",
    "velar": "Land Rover",
    "model y": "Tesla",
    "rolls royce": "Rolls-Royce",
    "rr ghost": "Rolls-Royce",
    "a m db11": "Aston Martin",
    "subaro": "Subaru",
    "suzuky": "Suzuki",
    "jaguer": "Jaguar",
    "volva": "Volvo",
    # Arabic transliterations of common makes
    "تويوتا": "Toyota",
    "نيسان": "Nissan",
    "ميتسوبيشي": "Mitsubishi",
    "هوندا": "Honda",
    "شيفروليه": "Chevrolet",
    "شيفروليت": "Chevrolet",
    "شفروليه": "Chevrolet",
    "شڤروليه": "Chevrolet",
    "شفر": "Chevrolet",
    "فورد": "Ford",
    "كيا": "Kia",
    "هيونداي": "Hyundai",
    "هيوندي": "Hyundai",
    "هونداي": "Hyundai",
    "بي ام دبليو": "BMW",
    "بي إم دبليو": "BMW",
    "مرسيدس": "Mercedes-Benz",
    "مرسيدس بنز": "Mercedes-Benz",
    "مرسيدسبنز": "Mercedes-Benz",
    "مرسدس": "Mercedes-Benz",
    "اودي": "Audi",
    "أودي": "Audi",
    "لكزس": "Lexus",
    "لكسز": "Lexus",
    "جيب": "Jeep",
    "دودج": "Dodge",
    "لاند روفر": "Land Rover",
    "لاند روڤر": "Land Rover",
    "لاندكروزر": "Toyota",
    "بورش": "Porsche",
    "انفنتي": "Infiniti",
    "إنفنتي": "Infiniti",
    "مازدا": "Mazda",
    "فولكس واجن": "Volkswagen",
    "فولكسفاجن": "Volkswagen",
    "سوبارو": "Subaru",
    "جي ام سي": "GMC",
    "g m c": "GMC",
    "جمس": "GMC",
    "كاديلاك": "Cadillac",
    "تيسلا": "Tesla",
    "سوزوكي": "Suzuki",
    "رينو": "Renault",
    "لاند كروزر": "Toyota",
    "برادو": "Toyota",
    "كامري": "Toyota",
    "كورولا": "Toyota",
    "يارس": "Toyota",
    "باترول": "Nissan",
    "بترول": "Nissan",
    "التيما": "Nissan",
    "باجيرو": "Mitsubishi",
    "مونتيرو": "Mitsubishi",
    "اكورد": "Honda",
    "أكورد": "Honda",
    "سيفيك": "Honda",
    "تاهو": "Chevrolet",
    "سوبربان": "Chevrolet",
    "اف 150": "Ford",
    "موستنج": "Ford",
    "اكسبلورر": "Ford",
    "رانجلر": "Jeep",
    "جراند شيروكي": "Jeep",
    "تشالنجر": "Dodge",
    "يوكن": "GMC",
    "سييرا": "GMC",
    "ديفندر": "Land Rover",
    "رنج روفر": "Land Rover",
    "رنج روڤر": "Land Rover",
    "طوارق": "Volkswagen",
    "بي ام": "BMW",
    "بي إم": "BMW",
    "فولكسفاغن": "Volkswagen",
    "ليكزس": "Lexus",
    "ميتسوبيشى": "Mitsubishi",
}

CANONICAL_MAKES: list[str] = [
    "Toyota",
    "Nissan",
    "Mitsubishi",
    "Honda",
    "Chevrolet",
    "Ford",
    "Kia",
    "Hyundai",
    "BMW",
    "Mercedes-Benz",
    "Audi",
    "Lexus",
    "Jeep",
    "Dodge",
    "Land Rover",
    "Porsche",
    "Infiniti",
    "Mazda",
    "Volkswagen",
    "Subaru",
    "Chrysler",
    "GMC",
    "Cadillac",
    "Acura",
    "Lincoln",
    "Genesis",
    "Tesla",
    "Volvo",
    "Mini",
    "Suzuki",
    "Renault",
    "Peugeot",
    "Jaguar",
    "Maserati",
    "Bentley",
    "Rolls-Royce",
    "Aston Martin",
    "Alfa Romeo",
]

_FUZZY_THRESHOLD = 85
# Preserve Arabic letters and Arabic-Indic digits while treating Arabic
# punctuation as separators, so aliases survive noisy marketplace titles.
_SEPARATOR_RE = re.compile(r"[^a-z0-9ء-ي٠-٩۰-۹]+")
_ARABIC_TRANSLATION = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ی": "ي",
        "ك": "ك",
        "ک": "ك",
        "ڤ": "ف",
        "ـ": "",
    }
)
_ARABIC_LETTERS_RE = re.compile(r"[ء-ي]")
_OCR_TRANSLATION = str.maketrans(
    {
        "0": "o",
        "1": "i",
        "3": "e",
        "4": "a",
        "5": "s",
        "7": "t",
        "8": "b",
    }
)


def _is_arabic_letter(char: str) -> bool:
    return bool(_ARABIC_LETTERS_RE.fullmatch(char.translate(_ARABIC_TRANSLATION)))


def _normalise_text(value: str) -> str:
    decoded = unquote_plus(html.unescape(value))
    normalised = unicodedata.normalize("NFKC", decoded).casefold()
    chars: list[str] = []
    for index, char in enumerate(normalised):
        category = unicodedata.category(char)
        if category[0] == "M":
            continue
        if category == "Cf":
            previous_char = chars[-1] if chars else ""
            next_char = next(
                (
                    candidate
                    for candidate in normalised[index + 1 :]
                    if unicodedata.category(candidate)[0] != "M"
                    and unicodedata.category(candidate) != "Cf"
                ),
                "",
            )
            if _is_arabic_letter(previous_char) and _is_arabic_letter(next_char):
                chars.append(" ")
            continue
        chars.append(char)

    without_marks = "".join(chars)
    return _SEPARATOR_RE.sub(" ", without_marks.translate(_ARABIC_TRANSLATION)).strip()


def _ocr_candidates(phrase: str) -> list[str]:
    variants: list[str] = []
    compact = phrase.replace(" ", "")
    deobfuscated = phrase.translate(_OCR_TRANSLATION)

    if deobfuscated != phrase:
        variants.append(deobfuscated)

    # Short badge-style makes often appear with punctuation in place of a
    # letter; once punctuation is stripped, a compact exact match is safer than
    # fuzzy matching a two-letter phrase.
    if compact == "ka":
        variants.append("k a")
        variants.append("kia")

    return variants

_NORMALISED_ALIASES = {
    _normalise_text(alias): make
    for alias, make in MAKE_ALIASES.items()
}
_NORMALISED_CANONICAL = {
    _normalise_text(make): make
    for make in CANONICAL_MAKES
}
_COMPACT_PREFIXES = sorted(
    {
        (normalised.replace(" ", ""), make)
        for normalised, make in (
            *_NORMALISED_ALIASES.items(),
            *_NORMALISED_CANONICAL.items(),
        )
        if len(normalised.replace(" ", "")) >= 6
        and (" " in normalised or make == normalised.title())
    },
    key=lambda item: len(item[0]),
    reverse=True,
)
_MAX_MAKE_TOKENS = max(
    len(make.split())
    for make in (*_NORMALISED_ALIASES.keys(), *_NORMALISED_CANONICAL.keys())
)


def normalise_make(title: str) -> str | None:
    """
    Extract and normalise the car make from a raw listing title.

    Strategy:
    1. Try exact match against MAKE_ALIASES dict (case-insensitive, after stripping).
    2. Try rapidfuzz.process.extractOne against canonical make list, threshold ≥ 85.
    3. Return None if no confident match.

    Returns the canonical make name (e.g. "Toyota", "Mercedes-Benz").
    """
    normalised = _normalise_text(title)
    if not normalised:
        return None

    alias_match = _NORMALISED_ALIASES.get(normalised)
    if alias_match is not None:
        return alias_match

    canonical_match = _NORMALISED_CANONICAL.get(normalised)
    if canonical_match is not None:
        return canonical_match

    for phrase in _candidate_phrases(normalised):
        alias_match = _NORMALISED_ALIASES.get(phrase)
        if alias_match is not None:
            return alias_match

        canonical_match = _NORMALISED_CANONICAL.get(phrase)
        if canonical_match is not None:
            return canonical_match

    compact_match = _compact_prefix_match(normalised)
    if compact_match is not None:
        return compact_match

    return _best_fuzzy_match(_candidate_phrases(normalised))


def _candidate_phrases(normalised_title: str) -> list[str]:
    tokens = normalised_title.split()
    phrases: list[str] = []

    for size in range(min(_MAX_MAKE_TOKENS, len(tokens)), 0, -1):
        for start in range(0, len(tokens) - size + 1):
            phrases.append(" ".join(tokens[start : start + size]))

    phrases.append(normalised_title)
    for phrase in tuple(phrases):
        phrases.extend(_ocr_candidates(phrase))
    return list(dict.fromkeys(phrases))


def _compact_prefix_match(normalised_title: str) -> str | None:
    for phrase in _candidate_phrases(normalised_title):
        compact_phrase = phrase.replace(" ", "")
        if not any(char.isdigit() for char in compact_phrase) and " " not in phrase:
            continue

        for compact_make, make in _COMPACT_PREFIXES:
            if compact_phrase.startswith(compact_make):
                return make

    return None


def _best_fuzzy_match(phrases: Iterable[str]) -> str | None:
    best_make: str | None = None
    best_score = 0.0

    for phrase in phrases:
        if len(phrase.replace(" ", "")) < 3:
            continue

        match = process.extractOne(
            phrase,
            CANONICAL_MAKES,
            scorer=fuzz.WRatio,
            processor=str.casefold,
        )
        if match is None:
            continue

        make, score, _ = match
        if score > best_score:
            best_make = make
            best_score = score

    if best_make is not None and best_score >= _FUZZY_THRESHOLD:
        return best_make

    return None
