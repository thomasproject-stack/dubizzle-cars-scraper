import json
import urllib.parse

import httpx
import pytest

from uae_cars_index.sources.dubizzle.algolia import (
    AlgoliaAuthError, AlgoliaClient, AlgoliaError,
)


def _client(handler):
    return AlgoliaClient("TESTAPP", "testkey", transport=httpx.MockTransport(handler))


def test_query_posts_encoded_params_and_parses_json():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["params"] = json.loads(request.content)["params"]
        seen["headers"] = request.headers
        return httpx.Response(200, json={"nbHits": 5, "hits": [{"id": 1}]})

    c = _client(handler)
    d = c.query('(category_v2.slug_paths:"motors/used-cars")', page=2, hits_per_page=100)
    assert d["nbHits"] == 5
    assert seen["url"] == "https://testapp-dsn.algolia.net/1/indexes/motors.com/query"
    assert "filters=" + urllib.parse.quote('(category_v2.slug_paths:"motors/used-cars")') in seen["params"]
    assert "hitsPerPage=100" in seen["params"] and "page=2" in seen["params"]
    assert seen["headers"]["X-Algolia-Application-Id"] == "TESTAPP"
    assert c.requests_made == 1


def test_facets_param_json_encoded():
    seen = {}

    def handler(request):
        seen["params"] = json.loads(request.content)["params"]
        return httpx.Response(200, json={"facets": {}})

    _client(handler).query("(x)", hits_per_page=0, facets=["category_v2.slug_paths"])
    assert "facets=" + urllib.parse.quote('["category_v2.slug_paths"]') in seen["params"]
    assert "maxValuesPerFacet=1000" in seen["params"]


def test_403_raises_auth_error_no_retry():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(403, text="blocked")

    with pytest.raises(AlgoliaAuthError):
        _client(handler).query("(x)")
    assert calls["n"] == 1


def test_5xx_retried_then_succeeds(monkeypatch):
    monkeypatch.setattr("uae_cars_index.sources.dubizzle.algolia.time.sleep", lambda s: None)
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(503, text="unavailable")
        return httpx.Response(200, json={"nbHits": 1})

    assert _client(handler).query("(x)")["nbHits"] == 1
    assert calls["n"] == 3


def test_persistent_5xx_raises(monkeypatch):
    monkeypatch.setattr("uae_cars_index.sources.dubizzle.algolia.time.sleep", lambda s: None)

    def handler(request):
        return httpx.Response(500, text="boom")

    with pytest.raises(AlgoliaError):
        _client(handler).query("(x)")
