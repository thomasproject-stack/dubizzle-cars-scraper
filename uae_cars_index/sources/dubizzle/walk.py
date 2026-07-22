"""Coverage-guarded recursive facet walk over Dubizzle's Algolia index (ADR-0001).

Retrieval is capped at PAGINATION_WINDOW hits per filter (paginationLimitedTo,
observed 10 000), so buckets above the window are subdivided: category slug ->
child slugs (make -> model) -> year -> price band. Every split appends a
NOT-catch-all bucket so hits missing the split facet are still collected.
Counts use hitsPerPage=0 queries, whose nbHits proved exhaustive (retrieval
nbHits on large filters is approximate: exhaustiveNbHits=false). A bucket that
cannot be subdivided below the window is flagged in SweepStats.truncated —
never silently dropped.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator

from uae_cars_index.sources.dubizzle.algolia import HITS_PER_PAGE, PAGINATION_WINDOW

SLUG_FACET = "category_v2.slug_paths"
YEAR_FACET = "details.Year.en.value"
PRICE_EDGES = [0, 25_000, 50_000, 75_000, 100_000, 150_000,
               200_000, 300_000, 500_000, 1_000_000]


@dataclass
class Bucket:
    label: str
    filters: str
    expected: int


@dataclass
class SweepStats:
    expected_root: int = 0
    expected_buckets: int = 0
    raw_collected: int = 0
    unique_ids: set[str] = field(default_factory=set)
    n_buckets: int = 0
    truncated: list[str] = field(default_factory=list)

    @property
    def coverage_pct(self) -> float:
        if not self.expected_root:
            return 0.0
        return round(100.0 * self.raw_collected / self.expected_root, 2)


def _slug_filter(slug: str) -> str:
    return f'({SLUG_FACET}:"{slug}")'


def _count(client, filters: str) -> int:
    """Exact match count. Plain queries on large filters return an approximate
    nbHits (exhaustiveNbHits=false, ~43k vs 36 955 real, proven live 2026-07-11);
    requesting any facet forces Algolia to count exhaustively, so retry with a
    cheap facet when the first answer is flagged approximate."""
    d = client.query(filters, hits_per_page=0)
    if d.get("exhaustiveNbHits") is False:
        d = client.query(filters, hits_per_page=0, facets=["language"])
    return int(d.get("nbHits") or 0)


def _facet_values(client, filters: str, facet: str) -> dict[str, int]:
    d = client.query(filters, hits_per_page=0, facets=[facet])
    return (d.get("facets") or {}).get(facet, {}) or {}


def _not_all(facet: str, values) -> str:
    return " AND ".join(f'NOT {facet}:"{v}"' for v in sorted(values))


def _plan(client, label, filters, expected, stats, window, slug, splitters):
    if expected <= window:
        return [Bucket(label, filters, expected)]

    if "slug" in splitters and slug is not None:
        children = {
            k: v for k, v in _facet_values(client, filters, SLUG_FACET).items()
            if k.count("/") == slug.count("/") + 1 and k.startswith(slug + "/")
        }
        if children:
            buckets = []
            for child in sorted(children):
                f = _slug_filter(child)
                n = _count(client, f)
                if n:
                    buckets.extend(_plan(client, child, f, n, stats, window, child, splitters))
            catchall = f"{_slug_filter(slug)} AND {_not_all(SLUG_FACET, children)}"
            n = _count(client, catchall)
            if n:
                rest = tuple(s for s in splitters if s != "slug")
                buckets.extend(_plan(client, f"{slug}/[off-slug]", catchall, n,
                                     stats, window, None, rest))
            if buckets:
                return buckets

    if "year" in splitters:
        years = _facet_values(client, filters, YEAR_FACET)
        if years:
            rest = tuple(s for s in splitters if s not in ("slug", "year"))
            buckets = []
            for y in sorted(years):
                f = f'{filters} AND ({YEAR_FACET}:"{y}")'
                n = _count(client, f)
                if n:
                    buckets.extend(_plan(client, f"{label}/y{y}", f, n,
                                         stats, window, None, rest))
            catchall = f"{filters} AND {_not_all(YEAR_FACET, years)}"
            n = _count(client, catchall)
            if n:
                buckets.extend(_plan(client, f"{label}/y?", catchall, n,
                                     stats, window, None, rest))
            if buckets:
                return buckets

    if "price" in splitters:
        bands = list(zip(PRICE_EDGES, PRICE_EDGES[1:])) + [(PRICE_EDGES[-1], None)]
        buckets = []
        for lo, hi in bands:
            cond = f"price >= {lo}" + (f" AND price < {hi}" if hi is not None else "")
            f = f"{filters} AND {cond}"
            n = _count(client, f)
            if n:
                tag = f"p{lo}-{hi}" if hi is not None else f"p{lo}+"
                buckets.extend(_plan(client, f"{label}/{tag}", f, n,
                                     stats, window, None, ()))
        if buckets:
            return buckets

    stats.truncated.append(f"{label} ({expected} > {window})")
    return [Bucket(label, filters, expected)]


def plan_buckets(client, root_slug: str = "motors/used-cars", stats: SweepStats | None = None,
                 window: int = PAGINATION_WINDOW):
    stats = stats if stats is not None else SweepStats()
    root_filter = _slug_filter(root_slug)
    stats.expected_root = _count(client, root_filter)
    buckets = _plan(client, root_slug, root_filter, stats.expected_root, stats, window,
                    root_slug, ("slug", "year", "price"))
    stats.expected_buckets = sum(b.expected for b in buckets)
    stats.n_buckets = len(buckets)
    return buckets, stats


def iter_bucket_hits(client, bucket: Bucket,
                     hits_per_page: int = HITS_PER_PAGE) -> Iterator[dict]:
    page = 0
    while True:
        d = client.query(bucket.filters, page=page, hits_per_page=hits_per_page)
        hits = d.get("hits", [])
        yield from hits
        page += 1
        if len(hits) < hits_per_page or page >= int(d.get("nbPages") or 0):
            break


def sweep(client, root_slug: str = "motors/used-cars",
          window: int = PAGINATION_WINDOW, hits_per_page: int = HITS_PER_PAGE):
    """Return (hit generator, stats); stats fill in as the generator is consumed."""
    stats = SweepStats()

    def _gen():
        buckets, _ = plan_buckets(client, root_slug, stats, window)
        for b in buckets:
            for hit in iter_bucket_hits(client, b, hits_per_page):
                stats.raw_collected += 1
                uid = hit.get("uuid") or hit.get("id")
                if uid is not None:
                    stats.unique_ids.add(str(uid))
                yield hit

    return _gen(), stats
