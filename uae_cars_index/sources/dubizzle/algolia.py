"""Direct client for Dubizzle's public Algolia search backend (ADR-0001).

The host `<app-id>-dsn.algolia.net` sits outside the anti-bot layer and is
reachable from any server. The API key is the site's public *search* key
(rotatable): a 401/403
raises AlgoliaAuthError so the caller can alert + wake the dormant fallback —
never a silent fallback to the bare datacenter IP.
"""
from __future__ import annotations

import json
import time
import urllib.parse

import httpx

DEFAULT_INDEX = "motors.com"
HITS_PER_PAGE = 1000        # server max observed live 2026-07-11
PAGINATION_WINDOW = 10_000  # observed paginationLimitedTo on motors.com
_RETRIES = 3


class AlgoliaError(Exception):
    pass


class AlgoliaAuthError(AlgoliaError):
    """401/403: the public search key was likely rotated."""


class AlgoliaClient:
    def __init__(self, app_id: str, api_key: str, index: str = DEFAULT_INDEX,
                 timeout: float = 25.0, transport: httpx.BaseTransport | None = None):
        self.url = f"https://{app_id.lower()}-dsn.algolia.net/1/indexes/{index}/query"
        self._http = httpx.Client(
            headers={
                "X-Algolia-Application-Id": app_id,
                "X-Algolia-API-Key": api_key,
                "User-Agent": "Algolia for Android (3.27.0); Android (11)",
                "Content-type": "application/json; charset=UTF-8",
            },
            timeout=timeout, transport=transport,
        )
        self.requests_made = 0

    def close(self) -> None:
        self._http.close()

    def query(self, filters: str, *, page: int = 0, hits_per_page: int = HITS_PER_PAGE,
              facets: list[str] | None = None, max_values_per_facet: int = 1000) -> dict:
        params = (f"filters={urllib.parse.quote(filters)}"
                  f"&hitsPerPage={hits_per_page}&page={page}")
        if facets:
            params += (f"&facets={urllib.parse.quote(json.dumps(facets))}"
                       f"&maxValuesPerFacet={max_values_per_facet}")
        last: Exception | None = None
        for attempt in range(_RETRIES):
            try:
                r = self._http.post(self.url, json={"params": params})
            except httpx.HTTPError as exc:
                last = exc
                time.sleep(2 ** attempt)
                continue
            self.requests_made += 1
            if r.status_code in (401, 403):
                raise AlgoliaAuthError(f"{r.status_code}: {r.text[:200]}")
            if r.status_code >= 500:
                last = AlgoliaError(f"{r.status_code}: {r.text[:200]}")
                time.sleep(2 ** attempt)
                continue
            if r.status_code != 200:
                raise AlgoliaError(f"{r.status_code}: {r.text[:200]}")
            return r.json()
        raise AlgoliaError(f"gave up after {_RETRIES} attempts: {last}")
