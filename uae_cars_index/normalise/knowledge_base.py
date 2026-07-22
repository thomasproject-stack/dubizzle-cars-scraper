"""Minimal trim-alias knowledge base.

Only the trim-alias tables are kept. An earlier version also loaded per-model
YAML files, but get_trim_aliases derives trims SOLELY from the in-memory
TRIM_ALIASES dict (the YAML fallback only re-canonicalises make/model and adds no
trims), so we drop the YAML dependency entirely. The tables below are the
canonical trim-alias data.
"""
from __future__ import annotations

import re

_LOOKUP_SEPARATOR_RE = re.compile(r"[\W_]+")

CIVIC_MODEL_ALIASES = (
    "Civic",
    "Civic Sedan",
    "Civic Coupe",
    "Civic Hatchback",
    "Civic Turbo",
    "Civic LX",
    "Civic EX",
    "Civic EX-L",
    "Civic EXL",
    "Civic EXi",
    "Civic RS",
    "Civic-RS",
    "Civic RS Turbo",
    "Civic RS-Turbo",
    "Civic Sport",
    "Civic Sport Touring",
    "Civic Touring",
    "Civic Hybrid",
    "Civic e:HEV",
    "Civic eHEV",
    "Civic VTi",
    "Civic VTI",
    "Civic Type R",
    "Civic Type-R",
    "Civic TypeR",
    "Civic Type R FK8",
    "Civic Type-R FK8",
    "Civic Type R FL5",
    "Civic Type-R FL5",
    "Civic Si",
    "Civic 1.5T",
    "Civic 1.5 Turbo",
    "Civic 1.8",
    "Civic 1.8L",
    "Civic 2.0",
    "Honda Civic",
    "Honda Civic Sedan",
    "Honda Civic Coupe",
    "Honda Civic Hatchback",
    "Honda Civic Turbo",
    "Honda Civic LX",
    "Honda Civic EX",
    "Honda Civic EX-L",
    "Honda Civic EXL",
    "Honda Civic EXi",
    "Honda Civic RS",
    "Honda Civic-RS",
    "Honda Civic RS Turbo",
    "Honda Civic RS-Turbo",
    "Honda Civic Sport",
    "Honda Civic Sport Touring",
    "Honda Civic Touring",
    "Honda Civic Hybrid",
    "Honda Civic e:HEV",
    "Honda Civic eHEV",
    "Honda Civic VTi",
    "Honda Civic VTI",
    "Honda Civic Type R",
    "Honda Civic Type-R",
    "Honda Civic TypeR",
    "Honda Civic Type R FK8",
    "Honda Civic Type-R FK8",
    "Honda Civic Type R FL5",
    "Honda Civic Type-R FL5",
    "Honda Civic Si",
    "Honda Civic 1.5T",
    "Honda Civic 1.5 Turbo",
    "Honda Civic 1.8",
    "Honda Civic 1.8L",
    "Honda Civic 2.0",
    "سيفيك",
    "سيفيك RS",
    "سيفيك RS توربو",
    "سيفيك Type R",
    "سيفيك تايب R",
    "سيفيك تايب آر",
    "هوندا سيفيك",
    "هوندا سيفيك RS",
    "هوندا سيفيك RS توربو",
    "هوندا سيفيك Type R",
    "هوندا سيفيك تايب R",
    "هوندا سيفيك تايب آر",
)

def _normalise_lookup(value: str) -> str:
    return _LOOKUP_SEPARATOR_RE.sub(" ", value.strip().casefold()).strip()

TRIM_ALIASES: dict[tuple[str, str], dict[str, str]] = {
    ("Toyota", "Camry"): {
        "le": "LE",
        "se": "SE",
        "sport": "SE",
        "xle": "XLE",
        "xle hybrid": "XLE",
        "hybrid xle": "XLE",
        "xse": "XSE",
        "xse hybrid": "XSE",
        "hybrid xse": "XSE",
        "gle": "GLE",
        "grande": "Grande",
        "limited": "Limited",
    },
    ("Nissan", "Patrol"): {
        "xe": "XE",
        "se": "SE",
        "le": "LE",
        "titanium": "Titanium",
        "le titanium": "Titanium",
        "platinum": "Platinum",
        "le platinum": "Platinum",
        "nismo": "Nismo",
        "super safari": "Super Safari",
        "safari": "Super Safari",
    },
    ("Mitsubishi", "Pajero"): {
        "gl": "GL",
        "glx": "GLX",
        "gls": "GLS",
        "gls high": "GLS",
        "signature": "Signature",
        "final edition": "Final Edition",
    },
    ("Honda", "Civic"): {
        "dx": "DX",
        "lx": "LX",
        "ex": "EX",
        "ex-l": "EX-L",
        "ex l": "EX-L",
        "exl": "EX-L",
        "exi": "EXi",
        "ex i": "EXi",
        "sport": "Sport",
        "sport touring": "Sport Touring",
        "rs": "RS",
        "rs turbo": "RS",
        "rs توربو": "RS",
        "turbo rs": "RS",
        "si": "Si",
        "touring": "Touring",
        "hybrid": "Hybrid",
        "e:hev": "Hybrid",
        "e hev": "Hybrid",
        "ehev": "Hybrid",
        "vti": "VTi",
        "vt i": "VTi",
        "1.5t": "1.5T",
        "1.5 turbo": "1.5T",
        "turbo": "1.5T",
        "1.8": "1.8",
        "1.8l": "1.8",
        "2.0": "2.0",
        "type r": "Type R",
        "type-r": "Type R",
        "typer": "Type R",
        "type r fk8": "Type R",
        "type-r fk8": "Type R",
        "type r fl5": "Type R",
        "type-r fl5": "Type R",
        "fk8": "Type R",
        "fl5": "Type R",
        "type آر": "Type R",
        "تايب r": "Type R",
        "تايب آر": "Type R",
        "تايب r fk8": "Type R",
        "تايب آر fk8": "Type R",
    },
    ("BMW", "3 Series"): {
        "316i": "316i",
        "318i": "318i",
        "320i": "320i",
        "328i": "328i",
        "330i": "330i",
        "340i": "340i",
        "m340i": "M340i",
        "m sport": "M Sport",
        "msport": "M Sport",
        "luxury line": "Luxury Line",
        "sport line": "Sport Line",
    },
    ("Mercedes-Benz", "C-Class"): {
        "c180": "C 180",
        "c 180": "C 180",
        "c200": "C 200",
        "c 200": "C 200",
        "c250": "C 250",
        "c 250": "C 250",
        "c300": "C 300",
        "c 300": "C 300",
        "amg line": "AMG Line",
        "avantgarde": "Avantgarde",
        "exclusive": "Exclusive",
    },
}
for _civic_model in CIVIC_MODEL_ALIASES:
    TRIM_ALIASES[("Honda", _civic_model)] = TRIM_ALIASES[("Honda", "Civic")]
TRIM_ALIASES[("Mercedes-Benz", "C Class")] = TRIM_ALIASES[("Mercedes-Benz", "C-Class")]
TRIM_ALIASES[("Mercedes Benz", "C-Class")] = TRIM_ALIASES[("Mercedes-Benz", "C-Class")]
TRIM_ALIASES[("Mercedes Benz", "C Class")] = TRIM_ALIASES[("Mercedes-Benz", "C-Class")]
TRIM_ALIASES[("Mercedes", "C-Class")] = TRIM_ALIASES[("Mercedes-Benz", "C-Class")]
TRIM_ALIASES[("Mercedes", "C Class")] = TRIM_ALIASES[("Mercedes-Benz", "C-Class")]
_TRIM_ALIASES_BY_KEY = {
    (make.casefold(), model.casefold()): aliases
    for (make, model), aliases in TRIM_ALIASES.items()
}
_TRIM_ALIASES_BY_NORMALIZED_KEY = {
    (_normalise_lookup(make), _normalise_lookup(model)): aliases
    for (make, model), aliases in TRIM_ALIASES.items()
}


def get_trim_aliases(make: str, model: str) -> dict[str, str]:
    key = (make.strip().casefold(), model.strip().casefold())
    aliases = _TRIM_ALIASES_BY_KEY.get(key)
    if aliases is None:
        aliases = _TRIM_ALIASES_BY_NORMALIZED_KEY.get(
            (_normalise_lookup(make), _normalise_lookup(model))
        )
    if aliases is not None:
        return dict(aliases)
    return {}
