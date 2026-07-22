"""Dubizzle source: Algolia sweep -> canonical rows (primary egress, ADR-0001)."""
from __future__ import annotations

from typing import Iterator

from uae_cars_index.sources.dubizzle.normalise import normalise_hit
from uae_cars_index.sources.dubizzle.walk import SweepStats, sweep


class DubizzleAlgoliaSource:
    name = "dubizzle-algolia"

    def __init__(self, client, root_slug: str = "motors/used-cars"):
        self._client = client
        self._root = root_slug
        self.stats: SweepStats | None = None
        self.skipped = 0

    def iter_listings(self) -> Iterator[dict]:
        gen, self.stats = sweep(self._client, self._root)
        for hit in gen:
            row = normalise_hit(hit)
            if row is None:
                self.skipped += 1
                continue
            yield row
