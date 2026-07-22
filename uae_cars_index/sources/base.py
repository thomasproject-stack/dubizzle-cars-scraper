"""Source protocol: any listings backend yields canonical rows (spec §3)."""
from __future__ import annotations

from typing import Iterable, Protocol


class Source(Protocol):
    name: str

    def iter_listings(self) -> Iterable[dict]: ...
