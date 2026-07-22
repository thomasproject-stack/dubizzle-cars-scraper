"""Car model and variant normalisation helpers."""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable
from urllib.parse import unquote_plus

from rapidfuzz import fuzz, process

MODEL_CATALOGUE: dict[str, list[str]] = {
    "Toyota": [
        "Camry",
        "Corolla",
        "Land Cruiser 300",
        "Land Cruiser 200",
        "Land Cruiser 70",
        "Land Cruiser",
        "Prado",
        "Yaris",
        "RAV4",
        "Hilux",
        "Fortuner",
        "Avalon",
        "Tundra",
    ],
    "Nissan": [
        "Patrol",
        "Altima",
        "Maxima",
        "Pathfinder",
        "X-Trail",
        "Armada",
        "Sentra",
        "Sunny",
        "Kicks",
        "Juke",
    ],
    "Mitsubishi": [
        "Pajero",
        "Eclipse Cross",
        "Outlander",
        "ASX",
        "L200",
        "Galant",
    ],
    "Honda": [
        "Accord",
        "Civic",
        "CR-V",
        "Pilot",
        "HR-V",
        "Odyssey",
        "Fit",
    ],
    "Chevrolet": [
        "Tahoe",
        "Suburban",
        "Silverado",
        "Trailblazer",
        "Equinox",
        "Malibu",
    ],
    "Ford": [
        "Explorer",
        "F-150",
        "Edge",
        "Mustang",
        "Bronco",
        "Ranger",
        "Escape",
    ],
    "BMW": [
        "3 Series",
        "5 Series",
        "7 Series",
        "X3",
        "X5",
        "X6",
        "X7",
        "M3",
        "M5",
    ],
    "Mercedes-Benz": [
        "C-Class",
        "E-Class",
        "S-Class",
        "GLE",
        "GLS",
        "GLC",
        "A-Class",
        "AMG GT",
    ],
    "Lexus": [
        "LX",
        "GX",
        "RX",
        "ES",
        "IS",
        "LS",
        "NX",
        "UX",
    ],
    "Land Rover": [
        "Discovery",
        "Defender",
        "Range Rover",
        "Range Rover Sport",
        "Freelander",
    ],
    "Hyundai": [
        "Accent",
        "Elantra",
        "Sonata",
        "Tucson",
        "Santa Fe",
        "i10",
        "i20",
    ],
    "Kia": [
        "Cerato",
        "Optima",
        "Picanto",
        "Sportage",
        "Sorento",
    ],
    "Volkswagen": [
        "Jetta",
        "Passat",
        "Golf",
        "Tiguan",
    ],
}

MODEL_ALIASES: dict[str, dict[str, str]] = {
    "Toyota": {
        "camary": "Camry",
        "camery": "Camry",
        "corola": "Corolla",
        "corrolla": "Corolla",
        "landcruiser": "Land Cruiser",
        "land cruiser": "Land Cruiser",
        "landcruiser300": "Land Cruiser 300",
        "landcruiser 300": "Land Cruiser 300",
        "landcruiser300r": "Land Cruiser 300",
        "landcruiser 300r": "Land Cruiser 300",
        "land cruiser 300": "Land Cruiser 300",
        "land cruiser 300r": "Land Cruiser 300",
        "lc300": "Land Cruiser 300",
        "lc300r": "Land Cruiser 300",
        "lc 300": "Land Cruiser 300",
        "lc 300r": "Land Cruiser 300",
        "300r": "Land Cruiser 300",
        "300 r": "Land Cruiser 300",
        "300 series": "Land Cruiser 300",
        "300series": "Land Cruiser 300",
        "series 300": "Land Cruiser 300",
        "series300": "Land Cruiser 300",
        "l c 300": "Land Cruiser 300",
        "l c300": "Land Cruiser 300",
        "l c300r": "Land Cruiser 300",
        "l c 300r": "Land Cruiser 300",
        "j300": "Land Cruiser 300",
        "j 300": "Land Cruiser 300",
        "fja300": "Land Cruiser 300",
        "fja 300": "Land Cruiser 300",
        "fja300r": "Land Cruiser 300",
        "fja 300r": "Land Cruiser 300",
        "vja300": "Land Cruiser 300",
        "vja 300": "Land Cruiser 300",
        "vja300r": "Land Cruiser 300",
        "vja 300r": "Land Cruiser 300",
        "grj300": "Land Cruiser 300",
        "grj 300": "Land Cruiser 300",
        "grj300r": "Land Cruiser 300",
        "grj 300r": "Land Cruiser 300",
        "gdj300": "Land Cruiser 300",
        "gdj 300": "Land Cruiser 300",
        "gdj300r": "Land Cruiser 300",
        "gdj 300r": "Land Cruiser 300",
        "landcruiser200": "Land Cruiser 200",
        "landcruiser 200": "Land Cruiser 200",
        "landcruiser200r": "Land Cruiser 200",
        "landcruiser 200r": "Land Cruiser 200",
        "land cruiser 200": "Land Cruiser 200",
        "land cruiser 200r": "Land Cruiser 200",
        "lc200": "Land Cruiser 200",
        "lc200r": "Land Cruiser 200",
        "lc 200": "Land Cruiser 200",
        "lc 200r": "Land Cruiser 200",
        "200r": "Land Cruiser 200",
        "200 r": "Land Cruiser 200",
        "200 series": "Land Cruiser 200",
        "200series": "Land Cruiser 200",
        "series 200": "Land Cruiser 200",
        "series200": "Land Cruiser 200",
        "l c 200": "Land Cruiser 200",
        "l c200": "Land Cruiser 200",
        "l c200r": "Land Cruiser 200",
        "l c 200r": "Land Cruiser 200",
        "j200": "Land Cruiser 200",
        "j 200": "Land Cruiser 200",
        "urj200": "Land Cruiser 200",
        "urj 200": "Land Cruiser 200",
        "urj200r": "Land Cruiser 200",
        "urj 200r": "Land Cruiser 200",
        "uzj200": "Land Cruiser 200",
        "uzj 200": "Land Cruiser 200",
        "uzj200r": "Land Cruiser 200",
        "uzj 200r": "Land Cruiser 200",
        "vdj200": "Land Cruiser 200",
        "vdj 200": "Land Cruiser 200",
        "vdj200r": "Land Cruiser 200",
        "vdj 200r": "Land Cruiser 200",
        "grj200": "Land Cruiser 200",
        "grj 200": "Land Cruiser 200",
        "grj200r": "Land Cruiser 200",
        "grj 200r": "Land Cruiser 200",
        "landcruiser70": "Land Cruiser 70",
        "landcruiser 70": "Land Cruiser 70",
        "land cruiser 70": "Land Cruiser 70",
        "lc70": "Land Cruiser 70",
        "lc 70": "Land Cruiser 70",
        "70 series": "Land Cruiser 70",
        "70series": "Land Cruiser 70",
        "series 70": "Land Cruiser 70",
        "series70": "Land Cruiser 70",
        "land cruiser 71": "Land Cruiser 70",
        "land cruiser 76": "Land Cruiser 70",
        "land cruiser 78": "Land Cruiser 70",
        "land cruiser 79": "Land Cruiser 70",
        "landcruiser71": "Land Cruiser 70",
        "landcruiser76": "Land Cruiser 70",
        "landcruiser78": "Land Cruiser 70",
        "landcruiser79": "Land Cruiser 70",
        "landcruiser 71": "Land Cruiser 70",
        "landcruiser 76": "Land Cruiser 70",
        "landcruiser 78": "Land Cruiser 70",
        "landcruiser 79": "Land Cruiser 70",
        "lc71": "Land Cruiser 70",
        "lc76": "Land Cruiser 70",
        "lc78": "Land Cruiser 70",
        "lc79": "Land Cruiser 70",
        "lc 71": "Land Cruiser 70",
        "lc 76": "Land Cruiser 70",
        "lc 78": "Land Cruiser 70",
        "lc 79": "Land Cruiser 70",
        "land cruiser prado": "Prado",
        "lc": "Land Cruiser",
        "praddo": "Prado",
        "rav 4": "RAV4",
        "rav4": "RAV4",
        "hi lux": "Hilux",
        "fortunar": "Fortuner",
        "furtuner": "Fortuner",
        # KSA Arabic aliases
        "كامري": "Camry",
        "كورولا": "Corolla",
        "لاند كروزر": "Land Cruiser",
        "لاندكروزر": "Land Cruiser",
        "لاند كروزر 300": "Land Cruiser 300",
        "لاند كروزر300": "Land Cruiser 300",
        "لاندكروزر 300": "Land Cruiser 300",
        "لاندكروزر300": "Land Cruiser 300",
        "لاند كروزر ٣٠٠": "Land Cruiser 300",
        "لاند كروزر٣٠٠": "Land Cruiser 300",
        "لاندكروزر ٣٠٠": "Land Cruiser 300",
        "لاندكروزر٣٠٠": "Land Cruiser 300",
        "لاند كروزر 200": "Land Cruiser 200",
        "لاند كروزر200": "Land Cruiser 200",
        "لاندكروزر 200": "Land Cruiser 200",
        "لاندكروزر200": "Land Cruiser 200",
        "لاند كروزر ٢٠٠": "Land Cruiser 200",
        "لاند كروزر٢٠٠": "Land Cruiser 200",
        "لاندكروزر ٢٠٠": "Land Cruiser 200",
        "لاندكروزر٢٠٠": "Land Cruiser 200",
        "لاند كروزر 70": "Land Cruiser 70",
        "لاند كروزر70": "Land Cruiser 70",
        "لاندكروزر 70": "Land Cruiser 70",
        "لاندكروزر70": "Land Cruiser 70",
        "لاند كروزر ٧٠": "Land Cruiser 70",
        "لاندكروزر ٧٠": "Land Cruiser 70",
        "لاندكروزر٧٠": "Land Cruiser 70",
        "لاند كروزر ٧٦": "Land Cruiser 70",
        "لاندكروزر ٧٦": "Land Cruiser 70",
        "لاندكروزر٧٦": "Land Cruiser 70",
        "لاند كروزر 79": "Land Cruiser 70",
        "لاند كروزر79": "Land Cruiser 70",
        "لاندكروزر 79": "Land Cruiser 70",
        "لاندكروزر79": "Land Cruiser 70",
        "لاند كروزر ٧٩": "Land Cruiser 70",
        "لاندكروزر ٧٩": "Land Cruiser 70",
        "لاندكروزر٧٩": "Land Cruiser 70",
        "هايلكس": "Hilux",
        "يارس": "Yaris",
    },
    "Nissan": {
        "petrol": "Patrol",
        "x trail": "X-Trail",
        "xtrail": "X-Trail",
        "patroll": "Patrol",
        "path finder": "Pathfinder",
        # KSA Arabic aliases
        "باترول": "Patrol",
        "التيما": "Altima",
        "صني": "Sunny",
        "سنترا": "Sentra",
    },
    "Mitsubishi": {
        "pajaro": "Pajero",
        "pajero": "Pajero",
        "eclipse": "Eclipse Cross",
        "out lander": "Outlander",
        "l 200": "L200",
        # KSA Arabic aliases
        "باجيرو": "Pajero",
        "لانسر": "Lancer",
    },
    "Honda": {
        "crv": "CR-V",
        "cr v": "CR-V",
        "hrv": "HR-V",
        "hr v": "HR-V",
        "oddysey": "Odyssey",
        "odyssey": "Odyssey",
        # KSA Arabic aliases
        "اكورد": "Accord",
        "أكورد": "Accord",
        "سيفيك": "Civic",
        "بايلوت": "Pilot",
    },
    "Chevrolet": {
        "trail blazer": "Trailblazer",
        "silverado": "Silverado",
    },
    "Ford": {
        "f150": "F-150",
        "f 150": "F-150",
        # KSA Arabic aliases
        "اف 150": "F-150",
        "اكسبلورر": "Explorer",
        "موستانج": "Mustang",
        "ايدج": "Edge",
    },
    "BMW": {
        "3series": "3 Series",
        "3 series": "3 Series",
        "320i": "3 Series",
        "330i": "3 Series",
        "5series": "5 Series",
        "5 series": "5 Series",
        "520i": "5 Series",
        "530i": "5 Series",
        "7series": "7 Series",
        "7 series": "7 Series",
        "730i": "7 Series",
        "740i": "7 Series",
        "x 3": "X3",
        "x 5": "X5",
        "x 6": "X6",
        "x 7": "X7",
        "m 3": "M3",
        "m 5": "M5",
        # KSA Arabic aliases
        "الفئة الخامسة": "5 Series",
        "الفئة الثالثة": "3 Series",
    },
    "Mercedes-Benz": {
        "c class": "C-Class",
        "cclass": "C-Class",
        "c200": "C-Class",
        "c300": "C-Class",
        "e class": "E-Class",
        "eclass": "E-Class",
        "e200": "E-Class",
        "e300": "E-Class",
        "s class": "S-Class",
        "sclass": "S-Class",
        "s500": "S-Class",
        "a class": "A-Class",
        "aclass": "A-Class",
        "amg gt": "AMG GT",
        # KSA Arabic aliases
        "اس كلاس": "S-Class",
        "سي كلاس": "C-Class",
        "اي كلاس": "E-Class",
    },
    "Lexus": {
        "lx570": "LX",
        "lx 570": "LX",
        "gx460": "GX",
        "gx 460": "GX",
        "rx350": "RX",
        "rx 350": "RX",
        "es350": "ES",
        "es 350": "ES",
        "is250": "IS",
        "is 250": "IS",
        "ls460": "LS",
        "ls 460": "LS",
    },
    "Land Rover": {
        "rangerover": "Range Rover",
        "range rover": "Range Rover",
        "range rover sport": "Range Rover Sport",
        "rr sport": "Range Rover Sport",
    },
    "Hyundai": {
        # English variants for i10/i20 (KSA-popular hatches)
        "i 10": "i10",
        "i-10": "i10",
        "i 20": "i20",
        "i-20": "i20",
        "santa fe": "Santa Fe",
        "santafe": "Santa Fe",
        # KSA Arabic aliases
        "اكسنت": "Accent",
        "النترا": "Elantra",
        "سوناتا": "Sonata",
        "توسان": "Tucson",
        "اي 10": "i10",
        "آي 10": "i10",
        "اي 20": "i20",
        "آي 20": "i20",
    },
    "Kia": {
        # KSA Arabic aliases
        "سيراتو": "Cerato",
        "اوبتيما": "Optima",
        "بيكانتو": "Picanto",
    },
    "Volkswagen": {
        # KSA Arabic aliases
        "جيتا": "Jetta",
        "باسات": "Passat",
    },
}

_FUZZY_THRESHOLD = 80
# Preserve Arabic block (؀-ۿ) so KSA model aliases survive normalisation.
_SEPARATOR_RE = re.compile(r"[^a-z0-9؀-ۿ]+")
_DIGIT_TRANSLATION = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
    "01234567890123456789",
)
_YEAR_RE = re.compile(r"^(?:19|20)\d{2}$")
_LAND_CRUISER_300_CODES = ("j300", "fja300", "vja300", "grj300", "gdj300")
_LAND_CRUISER_200_CODES = (
    "j200",
    "urj200",
    "urj201",
    "urj202",
    "uzj200",
    "vdj200",
    "grj200",
)
_LAND_CRUISER_GENERATION_CODES = (
    *_LAND_CRUISER_300_CODES,
    *_LAND_CRUISER_200_CODES,
)
_LAND_CRUISER_GENERATION_OCR_DIGITS = {
    "300": ("300", "30o", "3o0", "3oo"),
    "200": ("200", "20o", "2o0", "2oo"),
}
_LAND_CRUISER_GENERATION_WORD_SEQUENCES = {
    "300": (
        ("three", "hundred"),
        ("threehundred",),
        ("3", "hundred"),
        ("ثلاث", "ميه"),
        ("ثلاث", "مية"),
        ("ثلاث", "مئة"),
        ("ثلاثمية",),
        ("ثلاثمئة",),
        ("ثلاثمائة",),
    ),
    "200": (
        ("two", "hundred"),
        ("twohundred",),
        ("2", "hundred"),
        ("ميتين",),
        ("مئتين",),
        ("مائتين",),
        ("ميتان",),
        ("مئتان",),
        ("مائتان",),
    ),
}
_LAND_CRUISER_GENERATION_NUMBER_PATTERN = r"(?:3[o0][o0]|2[o0][o0])"
_LAND_CRUISER_TRIM_TOKENS = {
    "ax",
    "exr",
    "gx",
    "gxr",
    "vx",
    "vxr",
    "zx",
    "gr",
    "platinum",
    "sahara",
    "sport",
}
_LAND_CRUISER_TRIM_TOKEN_PAIRS = {
    ("gx", "r"),
    ("vx", "r"),
}
_LAND_CRUISER_300_TRIM_TOKEN_SEQUENCES = {
    ("gr",),
    ("gr", "sport"),
    ("gr", "s"),
    ("grs",),
    ("جي", "ار"),
    ("جي", "ار", "سبورت"),
}
_LAND_CRUISER_COMPACT_GENERATION_SUFFIXES = {
    *_LAND_CRUISER_TRIM_TOKENS,
    "grs",
    "grsport",
    "series",
    "limited",
    "vip",
    "premium",
    "edition",
    "final",
    "export",
    "import",
    "gcc",
    "uae",
}
_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN = "|".join(
    re.escape(token)
    for token in sorted(_LAND_CRUISER_COMPACT_GENERATION_SUFFIXES, key=len, reverse=True)
)
_LAND_CRUISER_GENERATION_DESCRIPTOR_TOKENS = {
    "model",
    "series",
    "gen",
    "generation",
    "shape",
    "موديل",
    "فئة",
    "جيل",
}
_LAND_CRUISER_300_ENGINE_TOKEN_SEQUENCES = {
    ("3", "3", "diesel"),
    ("3", "3", "l"),
    ("3", "3", "liter"),
    ("3", "3", "litre"),
    ("3", "3", "t"),
    ("3", "3", "td"),
    ("3", "3", "turbo"),
    ("3", "3", "tt"),
    ("3", "3", "twin", "turbo"),
    ("3", "3", "v6"),
    ("3", "5", "l"),
    ("3", "5", "liter"),
    ("3", "5", "litre"),
    ("3", "5", "t"),
    ("3", "5", "tt"),
    ("3", "5", "turbo"),
    ("3", "5", "twin", "turbo"),
    ("3", "5", "v6"),
    ("f33a", "ftv"),
    ("twin", "turbo"),
    ("turbo", "v6"),
    ("tt", "v6"),
    ("v35a", "fts"),
    ("v6", "twin", "turbo"),
    ("v6", "turbo"),
    ("v6", "tt"),
}
_LAND_CRUISER_300_ENGINE_CODES = {
    "f33aftv",
    "turbov6",
    "twinturbo",
    "v35afts",
    "v6tt",
    "v6turbo",
    "v6twinturbo",
}
_LAND_CRUISER_300_SHAPE_TOKEN_SEQUENCES = {
    ("300", "shape"),
    ("latest", "generation"),
    ("latest", "gen"),
    ("latest", "shape"),
    ("new", "generation"),
    ("new", "gen"),
    ("new", "model"),
    ("new", "shape"),
}
_LAND_CRUISER_200_YEAR_TRIM_TOKENS = _LAND_CRUISER_TRIM_TOKENS - {"gr", "sport"}
_LAND_CRUISER_200_ENGINE_TOKEN_SEQUENCES = {
    ("v6",),
    ("v8",),
    ("4", "0"),
    ("4", "5"),
    ("4", "6"),
    ("4", "7"),
    ("5", "7"),
    ("4", "0", "liter"),
    ("4", "0", "litre"),
    ("4", "5", "liter"),
    ("4", "5", "litre"),
    ("4", "6", "liter"),
    ("4", "6", "litre"),
    ("4", "7", "liter"),
    ("4", "7", "litre"),
    ("5", "7", "liter"),
    ("5", "7", "litre"),
}
_LAND_CRUISER_200_STRONG_ENGINE_TOKEN_SEQUENCES = {
    ("v8",),
    ("4", "5"),
    ("4", "6"),
    ("4", "7"),
    ("5", "7"),
    ("4", "5", "liter"),
    ("4", "5", "litre"),
    ("4", "6", "liter"),
    ("4", "6", "litre"),
    ("4", "7", "liter"),
    ("4", "7", "litre"),
    ("5", "7", "liter"),
    ("5", "7", "litre"),
    ("1vd", "ftv"),
    ("3ur", "fe"),
}
_LAND_CRUISER_200_STRONG_ENGINE_CODES = {
    "1vdftv",
    "3urfe",
}
_LAND_CRUISER_200_SHAPE_TOKEN_SEQUENCES = {
    ("200", "shape"),
    ("old", "generation"),
    ("old", "gen"),
    ("old", "model"),
    ("old", "shape"),
    ("previous", "generation"),
    ("previous", "gen"),
    ("previous", "model"),
    ("previous", "shape"),
}
_LAND_CRUISER_MILEAGE_TOKENS = {"km", "kms", "mileage", "mi", "miles", "كم"}
_LAND_CRUISER_POWER_TOKENS = {
    "hp",
    "bhp",
    "kw",
    "ps",
    "horsepower",
}
_LAND_CRUISER_AMOUNT_PREFIX_TOKENS = {
    "aed",
    "sar",
    "dhs",
    "dirham",
    "dirhams",
    "price",
    "asking",
    "درهم",
    "ريال",
}
_LAND_CRUISER_AMOUNT_SUFFIX_TOKENS = {
    *_LAND_CRUISER_AMOUNT_PREFIX_TOKENS,
    "k",
    "thousand",
    "الف",
    "ألف",
    "month",
    "monthly",
}
_ARABIC_TRANSLATION = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ی": "ي",
        "ک": "ك",
        "ـ": "",
    }
)
_NOISE_TOKENS = {
    "4wd",
    "awd",
    "gcc",
    "spec",
    "specs",
    "full",
    "option",
    "options",
    "clean",
    "excellent",
    "km",
    "kms",
    "mi",
    "miles",
    "mileage",
    "automatic",
    "auto",
    "manual",
    # Dubizzle-listing title boilerplate that has been polluting variants:
    # "AED 1596/month | 2025 Toyota Camry | GCC Specs | Ref#454851" used to
    # yield variant="Aed" because nothing filtered the dealer's prefix.
    "aed",
    "sar",
    "ref",
    "month",
    "monthly",
    "no",
    "accident",
    "warranty",
    "service",
    "history",
    "good",
    "condition",
    "top",
    "low",
    "high",
    "original",
    "paint",
    "model",
    "used",
    "new",
    "for",
    "sale",
    "للبيع",
    "كم",
}
_MAKE_ALIASES: dict[str, list[str]] = {
    "Chevrolet": ["Chevrolet", "Chevy", "شيفروليه", "شيفروليت"],
    "Mercedes-Benz": [
        "Mercedes-Benz",
        "Mercedes Benz",
        "Mercedes",
        "Merc",
        "مرسيدس",
        "مرسيدس بنز",
    ],
    "BMW": ["BMW", "بي ام دبليو", "بي إم دبليو"],
    "Land Rover": ["Land Rover", "Landrover", "لاند روفر"],
    "Toyota": ["Toyota", "تويوتا"],
    "Nissan": ["Nissan", "نيسان"],
    "Mitsubishi": ["Mitsubishi", "ميتسوبيشي"],
    "Honda": ["Honda", "هوندا"],
    "Ford": ["Ford", "فورد"],
    "Hyundai": ["Hyundai", "هيونداي", "هيوندي", "هونداي"],
    "Kia": ["Kia", "كيا"],
    "Volkswagen": ["Volkswagen", "VW", "فولكس واجن", "فولكسفاجن"],
}


def normalise_model(title: str, make: str, year: int | str | None = None) -> str | None:
    """
    Extract and normalise the car model from a raw listing title, given the make.

    Strategy:
    1. Strip the make name from the title.
    2. Look up MODEL_ALIASES[make] dict for known typos (case-insensitive).
    3. Try rapidfuzz match against MODEL_CATALOGUE[make] list, threshold >= 80.
    4. Return None if no confident match.

    Returns canonical model name (e.g. "Camry", "Land Cruiser", "X5").
    """
    canonical_make = _canonical_make(make)
    if canonical_make is None:
        return None

    normalised_title = _strip_make(_normalise_text(title), canonical_make)
    if not normalised_title:
        return None

    if canonical_make == "Toyota" and _contains_prado_context(normalised_title):
        return "Prado"

    generation_match = _generation_specific_model(
        normalised_title,
        canonical_make,
        _coerce_year(year),
    )
    if generation_match is not None:
        return generation_match

    catalogue = MODEL_CATALOGUE[canonical_make]
    catalogue_lookup = _NORMALISED_CATALOGUE[canonical_make]
    alias_lookup = _NORMALISED_ALIASES.get(canonical_make, {})

    phrases = _candidate_phrases(normalised_title, canonical_make)
    for phrase in phrases:
        alias_match = alias_lookup.get(phrase)
        if (
            alias_match is not None
            and not _is_numeric_continuation_generation_match(
                normalised_title, phrase, alias_match
            )
            and not _is_land_cruiser_generation_shadowed_by_other_model(
                normalised_title, alias_match
            )
            and not _is_land_cruiser_generation_year_conflict(
                normalised_title, alias_match
            )
        ):
            return alias_match

        catalogue_match = catalogue_lookup.get(phrase)
        if (
            catalogue_match is not None
            and not _is_numeric_continuation_generation_match(
                normalised_title, phrase, catalogue_match
            )
            and not _is_land_cruiser_generation_shadowed_by_other_model(
                normalised_title, catalogue_match
            )
            and not _is_land_cruiser_generation_year_conflict(
                normalised_title, catalogue_match
            )
        ):
            return catalogue_match

    return _best_fuzzy_match(phrases, catalogue, normalised_title)


def normalise_variant(title: str, make: str, model: str) -> str | None:
    """
    Extract trim/variant from the title after removing make + model.

    Returns best-effort string (e.g. "SE", "V6", "Sport", "Limited", "AMG") or None.
    Does not use fuzzy matching -- returns the leftover token most likely to be a trim.
    """
    canonical_make = _canonical_make(make) or make
    leftover = _strip_known_phrase(_normalise_text(title), canonical_make)

    aliases = _NORMALISED_ALIASES.get(canonical_make, {})
    normalised_model = _normalise_text(model)
    for alias, canonical_model in aliases.items():
        if _normalise_text(canonical_model) == normalised_model:
            leftover = _strip_known_phrase(leftover, alias)
    leftover = _strip_known_phrase(leftover, model)
    if canonical_make == "Toyota" and normalised_model in {
        "land cruiser 200",
        "land cruiser 300",
    }:
        leftover = _strip_land_cruiser_base_model(leftover)

    for token in leftover.split():
        if _is_variant_token(token):
            return _format_variant(token)

    return None


def _normalise_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", html.unescape(unquote_plus(value)))
    value = "".join(
        char
        for char in value
        if unicodedata.category(char)[0] != "M"
        and unicodedata.category(char) != "Cf"
    )
    return _SEPARATOR_RE.sub(
        " ",
        value.translate(_DIGIT_TRANSLATION).translate(_ARABIC_TRANSLATION).casefold(),
    ).strip()


_NORMALISED_MAKES = {_normalise_text(make): make for make in MODEL_CATALOGUE}
_NORMALISED_CATALOGUE = {
    make: {_normalise_text(model): model for model in models}
    for make, models in MODEL_CATALOGUE.items()
}
_NORMALISED_ALIASES = {
    make: {_normalise_text(alias): model for alias, model in aliases.items()}
    for make, aliases in MODEL_ALIASES.items()
}


def _canonical_make(make: str) -> str | None:
    normalised = _normalise_text(make)
    if not normalised:
        return None

    direct_match = _NORMALISED_MAKES.get(normalised)
    if direct_match is not None:
        return direct_match

    for canonical, aliases in _MAKE_ALIASES.items():
        if normalised in {_normalise_text(alias) for alias in aliases}:
            return canonical

    return None


def _strip_make(normalised_title: str, make: str) -> str:
    phrases = [make, *_MAKE_ALIASES.get(make, [])]
    stripped = normalised_title
    for phrase in phrases:
        stripped = _strip_known_phrase(stripped, phrase)
    return stripped


def _strip_known_phrase(normalised_title: str, phrase: str) -> str:
    normalised_phrase = _normalise_text(phrase)
    if not normalised_title or not normalised_phrase:
        return normalised_title

    pattern = re.compile(rf"(?:^|\s){re.escape(normalised_phrase)}(?:\s|$)")
    previous = None
    current = normalised_title
    while previous != current:
        previous = current
        current = pattern.sub(" ", current).strip()
        current = re.sub(r"\s+", " ", current)
    return current


def _strip_land_cruiser_base_model(normalised_title: str) -> str:
    for phrase in (
        "Land Cruiser",
        "Landcruiser",
        "LC",
        "لاند كروزر",
        "لاندكروزر",
    ):
        normalised_title = _strip_known_phrase(normalised_title, phrase)
    return normalised_title


def _candidate_phrases(normalised_title: str, make: str) -> list[str]:
    tokens = [
        token
        for token in normalised_title.split()
        if not _YEAR_RE.match(token) and token not in _NOISE_TOKENS
    ]
    if not tokens:
        return []

    max_catalogue_tokens = max(
        len(_normalise_text(model).split()) for model in MODEL_CATALOGUE[make]
    )
    max_alias_tokens = max(
        (len(alias.split()) for alias in _NORMALISED_ALIASES.get(make, {})),
        default=1,
    )
    max_tokens = min(max(max_catalogue_tokens, max_alias_tokens), len(tokens))

    phrases: list[str] = []
    for size in range(max_tokens, 0, -1):
        for start in range(0, len(tokens) - size + 1):
            phrases.append(" ".join(tokens[start : start + size]))

    phrases.append(" ".join(tokens))
    return list(dict.fromkeys(phrases))


def _generation_specific_model(
    normalised_title: str,
    make: str,
    structured_year: int | None = None,
) -> str | None:
    if make != "Toyota":
        return None

    if _contains_prado_context(normalised_title):
        return None

    title_year = _extract_year(normalised_title)
    year = title_year if title_year is not None else structured_year
    has_structured_year = structured_year is not None
    has_300_generation_signal = _has_land_cruiser_generation_signal(
        normalised_title, "300", "٣٠٠"
    )
    has_200_generation_signal = _has_land_cruiser_generation_signal(
        normalised_title, "200", "٢٠٠"
    )
    has_land_cruiser_context = _has_land_cruiser_context(normalised_title)

    if (
        not has_land_cruiser_context
        and not has_300_generation_signal
        and not has_200_generation_signal
    ):
        return None
    if (
        not has_land_cruiser_context
        and (has_300_generation_signal or has_200_generation_signal)
        and _has_other_toyota_model_context(normalised_title)
    ):
        return None

    if has_land_cruiser_context and _has_land_cruiser_70_generation_signal(
        normalised_title
    ):
        return "Land Cruiser 70"

    if has_300_generation_signal and has_200_generation_signal:
        can_be_300 = _is_land_cruiser_generation_year_compatible(
            year, "Land Cruiser 300"
        )
        can_be_200 = _is_land_cruiser_generation_year_compatible(
            year, "Land Cruiser 200"
        )
        if can_be_300 and not can_be_200:
            return "Land Cruiser 300"
        if can_be_200 and not can_be_300:
            return "Land Cruiser 200"
        return None

    # If the title explicitly says LC300/LC200 or 300/200 Series, trust that
    # marker over the year. The signal helpers already reject amount, mileage,
    # and power contexts such as "AED 300k", "300 km", or "300 hp".
    if has_300_generation_signal:
        return "Land Cruiser 300"

    if has_200_generation_signal:
        return "Land Cruiser 200"

    can_be_300 = _is_land_cruiser_generation_year_compatible(
        year, "Land Cruiser 300"
    )
    can_be_200 = _is_land_cruiser_generation_year_compatible(
        year, "Land Cruiser 200"
    )

    # Engine tokens are often more reliable than the scraped/model-year field:
    # UAE ads can list registration year, import year, or stale structured data.
    if _has_land_cruiser_300_engine_signal(normalised_title):
        return "Land Cruiser 300"

    if _has_land_cruiser_300_shape_signal(normalised_title):
        return "Land Cruiser 300"

    if _has_land_cruiser_300_trim_signal(normalised_title) and can_be_300:
        return "Land Cruiser 300"

    if _has_land_cruiser_200_strong_engine_signal(normalised_title):
        return "Land Cruiser 200"

    if _has_land_cruiser_200_shape_signal(normalised_title):
        return "Land Cruiser 200"

    if year is not None and year >= 2022:
        return "Land Cruiser 300"
    if (
        year is not None
        and 2008 <= year <= 2021
        and _has_land_cruiser_200_year_context(normalised_title)
    ):
        return "Land Cruiser 200"
    if has_structured_year and has_land_cruiser_context and year is not None:
        if year >= 2022:
            return "Land Cruiser 300"
        if 2008 <= year <= 2021:
            return "Land Cruiser 200"

    return None


def _is_land_cruiser_generation_year_conflict(
    normalised_title: str,
    model: str,
) -> bool:
    return not _is_land_cruiser_generation_year_compatible(
        _extract_year(normalised_title),
        model,
    )


def _is_land_cruiser_generation_year_compatible(
    year: int | None,
    model: str,
) -> bool:
    if year is None:
        return True
    if model == "Land Cruiser 300":
        return year >= 2021
    if model == "Land Cruiser 200":
        return year <= 2021
    return True


def _coerce_year(year: int | str | None) -> int | None:
    if year is None:
        return None
    if isinstance(year, int):
        return year
    year_text = str(year).strip()
    if _YEAR_RE.match(year_text):
        return int(year_text)
    return None


def _has_land_cruiser_context(normalised_title: str) -> bool:
    if _contains_generation_code(normalised_title, _LAND_CRUISER_GENERATION_CODES):
        return True
    if _contains_compact_lc_generation(normalised_title):
        return True

    return any(
        re.search(pattern, normalised_title)
        for pattern in (
            r"\bland\s+cruiser\b",
            r"\blandcruiser\b",
            r"\blc\b",
            r"\bl\s+c\b",
            r"\bلاند\s+كروزر\b",
            r"\bلاندكروزر\b",
        )
    )


def _contains_compact_lc_generation(normalised_title: str) -> bool:
    return (
        re.search(
            rf"\b(?:land\s*cruiser|landcruiser|l\s*c)\s*"
            rf"{_LAND_CRUISER_GENERATION_NUMBER_PATTERN}r?"
            rf"(?:(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*)?\b",
            normalised_title,
        )
        is not None
        or re.search(
            rf"\b(?:land\s*cruiser|landcruiser|l\s*c)\s*"
            rf"(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*"
            rf"{_LAND_CRUISER_GENERATION_NUMBER_PATTERN}r?\b",
            normalised_title,
        )
        is not None
        or re.search(
            rf"\b(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*"
            rf"(?:land\s*cruiser|landcruiser|l\s*c)\s*"
            rf"{_LAND_CRUISER_GENERATION_NUMBER_PATTERN}r?\b",
            normalised_title,
        )
        is not None
    )


def _contains_prado_context(normalised_title: str) -> bool:
    return re.search(r"\bprado\b", normalised_title) is not None


def _has_other_toyota_model_context(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    if not tokens:
        return False

    phrases = {
        " ".join(tokens[start : start + size])
        for size in range(min(3, len(tokens)), 0, -1)
        for start in range(0, len(tokens) - size + 1)
    }
    non_land_cruiser_models = {
        _normalise_text(model)
        for model in MODEL_CATALOGUE["Toyota"]
        if not model.startswith("Land Cruiser")
    }
    non_land_cruiser_aliases = {
        alias
        for alias, model in _NORMALISED_ALIASES.get("Toyota", {}).items()
        if not model.startswith("Land Cruiser")
    }
    return bool(phrases & (non_land_cruiser_models | non_land_cruiser_aliases))


def _has_land_cruiser_generation_signal(
    normalised_title: str,
    western_digits: str,
    arabic_indic_digits: str,
) -> bool:
    if _has_spelled_land_cruiser_generation_signal(normalised_title, western_digits):
        return True

    digit_options = (
        *_LAND_CRUISER_GENERATION_OCR_DIGITS[western_digits],
        arabic_indic_digits,
    )
    generation_codes = (
        _LAND_CRUISER_300_CODES if western_digits == "300" else _LAND_CRUISER_200_CODES
    )
    if _contains_generation_code(normalised_title, generation_codes):
        return True

    for digits in digit_options:
        digit_with_optional_suffix = rf"{digits}r?"
        mileage_token_pattern = "|".join(
            re.escape(token) for token in _LAND_CRUISER_MILEAGE_TOKENS
        )
        amount_token_pattern = "|".join(
            re.escape(token) for token in _LAND_CRUISER_AMOUNT_SUFFIX_TOKENS
        )
        power_token_pattern = "|".join(
            re.escape(token) for token in _LAND_CRUISER_POWER_TOKENS
        )
        standalone_generation = (
            rf"{digit_with_optional_suffix}\b"
            rf"(?!\s+(?:\d{{3}}(?:km|kms)?\b|(?:{mileage_token_pattern})\b"
            rf"|(?:{amount_token_pattern})\b|(?:{power_token_pattern})\b))"
        )

        if re.search(
            rf"\bland\s+cruiser\s+{standalone_generation}",
            normalised_title,
        ):
            return True
        if _has_descriptor_land_cruiser_generation_signal(normalised_title, digits):
            return True
        if re.search(
            rf"\blandcruiser{digit_with_optional_suffix}\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\blandcruiser\s+{standalone_generation}",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\bلاند\s+كروزر\s+{standalone_generation}",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\bلاندكروزر{digit_with_optional_suffix}\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\bلاندكروزر\s+{standalone_generation}",
            normalised_title,
        ):
            return True
        if re.search(rf"\blc{digit_with_optional_suffix}\b", normalised_title):
            return True
        if re.search(rf"\blc\s+{standalone_generation}", normalised_title):
            return True
        if re.search(
            rf"\bl\s+c\s+{standalone_generation}",
            normalised_title,
        ):
            return True
        if re.search(rf"\b{digits}\s+series\b", normalised_title):
            return True
        if re.search(rf"\b{digits}r?series\b", normalised_title):
            return True
        if re.search(rf"\bseries\s+{digits}\b", normalised_title):
            return True
        if re.search(rf"\bseries{digits}r?\b", normalised_title):
            return True
        if re.search(rf"\b{digits}\s+سلسلة\b", normalised_title):
            return True
        if re.search(rf"\bسلسلة\s+{digits}\b", normalised_title):
            return True

        if _has_reversed_land_cruiser_generation_signal(normalised_title, digits):
            return True

        compact_generation = rf"{digits}r?"
        if re.search(
            rf"\b(?:land\s+cruiser|landcruiser|lc|l\s+c)\s*"
            rf"{compact_generation}(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\b(?:land\s+cruiser|landcruiser|lc|l\s+c)\s*"
            rf"(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN}){compact_generation}\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\b(?:land\s+cruiser|landcruiser|lc|l\s+c)\s*"
            rf"(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*{compact_generation}\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\b(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*"
            rf"(?:land\s+cruiser|landcruiser|lc|l\s+c)\s*{compact_generation}\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\b{compact_generation}(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN})[a-z]*\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\b(?:{_LAND_CRUISER_COMPACT_GENERATION_SUFFIX_PATTERN}){compact_generation}\b",
            normalised_title,
        ):
            return True

        if _has_trim_adjacent_generation_number(normalised_title, digits):
            return True

    return False


def _has_spelled_land_cruiser_generation_signal(
    normalised_title: str,
    western_digits: str,
) -> bool:
    tokens = normalised_title.split()
    sequences = _LAND_CRUISER_GENERATION_WORD_SEQUENCES[western_digits]
    compact_land_cruiser_tokens = {"landcruiser", "lc", "لاندكروزر"}
    land_cruiser_pairs = {
        ("land", "cruiser"),
        ("l", "c"),
        ("لاند", "كروزر"),
    }

    for sequence in sequences:
        size = len(sequence)
        for start in range(0, len(tokens) - size + 1):
            if tuple(tokens[start : start + size]) != sequence:
                continue

            previous_token = tokens[start - 1] if start > 0 else None
            previous_pair = (
                (tokens[start - 2], previous_token)
                if previous_token is not None and start > 1
                else None
            )
            next_token = tokens[start + size] if start + size < len(tokens) else None
            next_pair = (
                (next_token, tokens[start + size + 1])
                if next_token is not None and start + size + 1 < len(tokens)
                else None
            )

            if previous_token in compact_land_cruiser_tokens:
                return True
            if previous_pair in land_cruiser_pairs:
                return True
            if next_token in compact_land_cruiser_tokens:
                return True
            if next_pair in land_cruiser_pairs:
                return True
            if previous_token == "series" or next_token == "series":
                return True

    return False


def _has_descriptor_land_cruiser_generation_signal(
    normalised_title: str,
    digits: str,
) -> bool:
    tokens = normalised_title.split()
    generation_tokens = {digits, f"{digits}r"}
    compact_land_cruiser_tokens = {"landcruiser", "lc", "لاندكروزر"}
    land_cruiser_pairs = {
        ("land", "cruiser"),
        ("l", "c"),
        ("لاند", "كروزر"),
    }

    for index, token in enumerate(tokens):
        if token not in generation_tokens or _is_non_generation_number_context(
            tokens, index
        ):
            continue

        if (
            index >= 2
            and tokens[index - 1] in _LAND_CRUISER_GENERATION_DESCRIPTOR_TOKENS
            and tokens[index - 2] in compact_land_cruiser_tokens
        ):
            return True
        if (
            index >= 3
            and tokens[index - 1] in _LAND_CRUISER_GENERATION_DESCRIPTOR_TOKENS
            and (tokens[index - 3], tokens[index - 2]) in land_cruiser_pairs
        ):
            return True

        if (
            index + 2 < len(tokens)
            and tokens[index + 1] in _LAND_CRUISER_GENERATION_DESCRIPTOR_TOKENS
            and tokens[index + 2] in compact_land_cruiser_tokens
        ):
            return True
        if (
            index + 3 < len(tokens)
            and tokens[index + 1] in _LAND_CRUISER_GENERATION_DESCRIPTOR_TOKENS
            and (tokens[index + 2], tokens[index + 3]) in land_cruiser_pairs
        ):
            return True

    return False


def _has_reversed_land_cruiser_generation_signal(
    normalised_title: str,
    digits: str,
) -> bool:
    tokens = normalised_title.split()
    generation_tokens = {digits, f"{digits}r"}
    for index, token in enumerate(tokens):
        if token not in generation_tokens or _is_non_generation_number_context(
            tokens, index
        ):
            continue

        next_token = tokens[index + 1] if index + 1 < len(tokens) else None
        next_pair = (
            (next_token, tokens[index + 2])
            if next_token is not None and index + 2 < len(tokens)
            else None
        )
        if next_token in {"landcruiser", "lc", "لاندكروزر"}:
            return True
        if next_pair in {("land", "cruiser"), ("l", "c"), ("لاند", "كروزر")}:
            return True

    return False


def _has_land_cruiser_70_generation_signal(normalised_title: str) -> bool:
    for digits in ("70", "71", "76", "78", "79"):
        if re.search(
            rf"\b(?:land\s+cruiser|landcruiser|lc|l\s+c)\s*{digits}\b",
            normalised_title,
        ):
            return True
        if re.search(
            rf"\b(?:لاند\s+كروزر|لاندكروزر)\s*{digits}\b",
            normalised_title,
        ):
            return True
        if re.search(rf"\b{digits}\s+series\b", normalised_title):
            return True
        if re.search(rf"\b{digits}series\b", normalised_title):
            return True
        if re.search(rf"\bseries\s+{digits}\b", normalised_title):
            return True
        if re.search(rf"\bseries{digits}\b", normalised_title):
            return True

    return False


def _has_trim_adjacent_generation_number(
    normalised_title: str,
    digits: str,
) -> bool:
    tokens = normalised_title.split()
    for index, token in enumerate(tokens):
        if token != digits:
            continue

        previous_token = tokens[index - 1] if index > 0 else None
        previous_pair = (
            (tokens[index - 2], previous_token)
            if previous_token is not None and index > 1
            else None
        )
        next_token = tokens[index + 1] if index + 1 < len(tokens) else None
        if _is_non_generation_number_context(tokens, index):
            continue
        if (
            previous_token in _LAND_CRUISER_TRIM_TOKENS
            or previous_pair in _LAND_CRUISER_TRIM_TOKEN_PAIRS
            or next_token in _LAND_CRUISER_TRIM_TOKENS
        ):
            return True

    return False


def _has_land_cruiser_300_trim_signal(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    return any(
        _has_token_sequence(tokens, sequence) for sequence in _LAND_CRUISER_300_TRIM_TOKEN_SEQUENCES
    )


def _has_land_cruiser_300_shape_signal(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    return any(
        _has_token_sequence(tokens, sequence)
        for sequence in _LAND_CRUISER_300_SHAPE_TOKEN_SEQUENCES
    )


def _has_land_cruiser_300_engine_signal(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    if any(token in _LAND_CRUISER_300_ENGINE_CODES for token in tokens):
        return True
    if any(
        _has_token_sequence(tokens, sequence)
        for sequence in _LAND_CRUISER_300_ENGINE_TOKEN_SEQUENCES
    ):
        return True

    return (
        re.search(
            r"\b3\s+(?:3|5)\s*"
            r"(?:l|liter|litre|d|diesel|t|td|tt|turbo|turbo\s+diesel|v6)\b",
            normalised_title,
        )
        is not None
    )


def _has_land_cruiser_200_shape_signal(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    return any(
        _has_token_sequence(tokens, sequence)
        for sequence in _LAND_CRUISER_200_SHAPE_TOKEN_SEQUENCES
    )


def _has_land_cruiser_200_strong_engine_signal(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    if any(token in _LAND_CRUISER_200_STRONG_ENGINE_CODES for token in tokens):
        return True
    if any(
        _has_token_sequence(tokens, sequence)
        for sequence in _LAND_CRUISER_200_STRONG_ENGINE_TOKEN_SEQUENCES
    ):
        return True

    return (
        re.search(
            r"\b(?:4\s+5|4\s+6|4\s+7|5\s+7)\s*"
            r"(?:l|liter|litre|d|v8|diesel)?\b",
            normalised_title,
        )
        is not None
    )


def _has_land_cruiser_200_year_context(normalised_title: str) -> bool:
    tokens = normalised_title.split()
    token_pairs = set(zip(tokens, tokens[1:], strict=False))
    if any(token in _LAND_CRUISER_200_YEAR_TRIM_TOKENS for token in tokens):
        return True
    if token_pairs & _LAND_CRUISER_TRIM_TOKEN_PAIRS:
        return True
    return _has_land_cruiser_200_engine_signal(normalised_title, tokens)


def _has_land_cruiser_200_engine_signal(
    normalised_title: str,
    tokens: list[str],
) -> bool:
    if any(
        _has_token_sequence(tokens, sequence)
        for sequence in _LAND_CRUISER_200_ENGINE_TOKEN_SEQUENCES
    ):
        return True

    return (
        re.search(
            r"\b(?:4\s+0|4\s+5|4\s+6|4\s+7|5\s+7)\s*"
            r"(?:l|liter|litre|d|diesel)?\b",
            normalised_title,
        )
        is not None
    )


def _has_token_sequence(tokens: list[str], sequence: tuple[str, ...]) -> bool:
    size = len(sequence)
    if size == 0:
        return False
    return any(tuple(tokens[index : index + size]) == sequence for index in range(len(tokens)))


def _is_numeric_continuation_generation_match(
    normalised_title: str,
    phrase: str,
    model: str,
) -> bool:
    if model not in {"Land Cruiser 200", "Land Cruiser 300"}:
        return False

    generation_tokens = (
        {"200", "200r", "20o", "20or", "2o0", "2o0r", "2oo", "2oor"}
        if model == "Land Cruiser 200"
        else {"300", "300r", "30o", "30or", "3o0", "3o0r", "3oo", "3oor"}
    )
    if generation_tokens.isdisjoint(phrase.split()):
        return False

    tokens = normalised_title.split()
    phrase_tokens = phrase.split()
    phrase_size = len(phrase_tokens)
    for start in range(0, len(tokens) - phrase_size):
        if tokens[start : start + phrase_size] != phrase_tokens:
            continue
        generation_index = start + phrase_size - 1
        if _is_amount_context(tokens, generation_index):
            return True

    matching_indexes = [
        index for index, token in enumerate(tokens) if token in generation_tokens
    ]
    return bool(matching_indexes) and all(
        _is_amount_context(tokens, index) for index in matching_indexes
    )


def _is_land_cruiser_generation_shadowed_by_other_model(
    normalised_title: str,
    model: str,
) -> bool:
    return (
        model in {"Land Cruiser 200", "Land Cruiser 300"}
        and not _has_land_cruiser_context(normalised_title)
        and _has_other_toyota_model_context(normalised_title)
    )


def _is_followed_by_mileage_context(next_token: str | None) -> bool:
    return next_token is not None and (
        re.fullmatch(r"\d{3}(?:km|kms)?", next_token) is not None
        or next_token in _LAND_CRUISER_MILEAGE_TOKENS
    )


def _is_amount_context(tokens: list[str], index: int) -> bool:
    previous_token = tokens[index - 1] if index > 0 else None
    next_token = tokens[index + 1] if index + 1 < len(tokens) else None
    return (
        _is_followed_by_mileage_context(next_token)
        or previous_token in _LAND_CRUISER_AMOUNT_PREFIX_TOKENS
        or next_token in _LAND_CRUISER_AMOUNT_SUFFIX_TOKENS
        or next_token in _LAND_CRUISER_POWER_TOKENS
    )


def _is_non_generation_number_context(tokens: list[str], index: int) -> bool:
    return _is_amount_context(tokens, index)


def _contains_generation_code(normalised_title: str, codes: Iterable[str]) -> bool:
    tokens = normalised_title.split()
    candidates = set(tokens)
    candidates.update(f"{tokens[i]}{tokens[i + 1]}" for i in range(len(tokens) - 1))
    return any(
        candidate == code or re.fullmatch(rf"{re.escape(code)}[a-z]+", candidate)
        for candidate in candidates
        for code in codes
    )


def _extract_year(normalised_title: str) -> int | None:
    for token in normalised_title.split():
        if _YEAR_RE.match(token):
            return int(token)
    return None


def _best_fuzzy_match(
    phrases: Iterable[str],
    catalogue: list[str],
    normalised_title: str | None = None,
) -> str | None:
    best_model: str | None = None
    best_score = 0.0

    for phrase in phrases:
        match = process.extractOne(
            phrase,
            catalogue,
            scorer=fuzz.WRatio,
            processor=_normalise_text,
        )
        if match is None:
            continue

        model, score, _ = match
        if (
            model in {"Land Cruiser 200", "Land Cruiser 300"}
            and _is_bare_generation_phrase(phrase)
        ):
            continue
        if normalised_title is not None and _is_numeric_continuation_generation_match(
            normalised_title, phrase, model
        ):
            continue
        if (
            normalised_title is not None
            and _is_land_cruiser_generation_shadowed_by_other_model(
                normalised_title, model
            )
        ):
            continue
        if normalised_title is not None and _is_land_cruiser_generation_year_conflict(
            normalised_title, model
        ):
            continue

        if score > best_score:
            best_model = model
            best_score = score

    if best_model is not None and best_score >= _FUZZY_THRESHOLD:
        return best_model

    return None


def _is_bare_generation_phrase(phrase: str) -> bool:
    return phrase in {
        "200",
        "200r",
        "20o",
        "20or",
        "2o0",
        "2o0r",
        "2oo",
        "2oor",
        "300",
        "300r",
        "30o",
        "30or",
        "3o0",
        "3o0r",
        "3oo",
        "3oor",
    }


def _is_variant_token(token: str) -> bool:
    return (
        token not in _NOISE_TOKENS
        and not _YEAR_RE.match(token)
        and not token.isdigit()
        and len(token) >= 2
    )


def _format_variant(token: str) -> str:
    if any(char.isdigit() for char in token):
        return token.upper()

    upper_variants = {
        "amg",
        "hse",
        "se",
        "le",
        "xe",
        "xl",
        "xle",
        "v6",
        "v8",
        "ax",
        "exr",
        "gx",
        "gxr",
        "vx",
        "vxr",
        "zx",
        "gr",
    }
    if token in upper_variants:
        return token.upper()

    return token.title()
