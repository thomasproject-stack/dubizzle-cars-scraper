"""Tests for the vendored trim detector.

detect_trim resolves a canonical trim from a listing title, but only for the
handful of make/model pairs with a known alias table (Camry, Patrol, Pajero,
Civic, BMW 3 Series, Merc C-Class). Everything else returns None — n/a, never
guessed.
"""
from __future__ import annotations

from uae_cars_index.normalise.trim import detect_trim


def test_detect_trim_known_model_exact_alias():
    assert detect_trim("2019 Toyota Camry SE clean", "Toyota", "Camry") == "SE"
    assert detect_trim("Toyota Camry XLE Hybrid 2021", "Toyota", "Camry") == "XLE"


def test_detect_trim_nissan_patrol():
    assert detect_trim("Nissan Patrol Platinum 2020", "Nissan", "Patrol") == "Platinum"


def test_detect_trim_unknown_model_is_none():
    # Kia Rio has no alias table -> n/a, not a fabricated trim
    assert detect_trim("2019 Kia Rio LX", "Kia", "Rio") is None


def test_detect_trim_no_match_in_known_model_is_none():
    # "S" is not a Camry alias (the table has le/se/sport/xle/...) -> None
    assert detect_trim("2019 Toyota Camry | V4 | Ref#967", "Toyota", "Camry") is None
