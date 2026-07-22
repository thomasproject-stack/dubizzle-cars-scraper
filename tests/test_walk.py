from uae_cars_index.sources.dubizzle import walk

UC = "motors/used-cars"
TOY = "motors/used-cars/toyota"
NIS = "motors/used-cars/nissan"
SF = walk.SLUG_FACET
YF = walk.YEAR_FACET


def F(slug):
    return f'({SF}:"{slug}")'


class FakeClient:
    """Canned Algolia responses keyed by (filters, kind)."""

    def __init__(self, canned):
        self.canned = canned

    def query(self, filters, *, page=0, hits_per_page=1000, facets=None,
              max_values_per_facet=1000):
        if facets:
            return self.canned[(filters, f"facets:{facets[0]}")]
        if hits_per_page == 0:
            return self.canned[(filters, "count")]
        return self.canned.get((filters, f"page{page}"), {"hits": [], "nbPages": 0})


def _hits(prefix, n):
    return [{"uuid": f"{prefix}{i}", "price": 1000 + i} for i in range(n)]


def _zero_price_bands(filters):
    out = {}
    bands = list(zip(walk.PRICE_EDGES, walk.PRICE_EDGES[1:])) + [(walk.PRICE_EDGES[-1], None)]
    for lo, hi in bands:
        cond = f"price >= {lo}" + (f" AND price < {hi}" if hi is not None else "")
        out[(f"{filters} AND {cond}", "count")] = {"nbHits": 0}
    return out


def _canned_tree():
    toy_y2020 = f'{F(TOY)} AND ({YF}:"2020")'
    toy_y2021 = f'{F(TOY)} AND ({YF}:"2021")'
    toy_ynone = f'{F(TOY)} AND NOT {YF}:"2020" AND NOT {YF}:"2021"'
    uc_catchall = f'{F(UC)} AND NOT {SF}:"{NIS}" AND NOT {SF}:"{TOY}"'
    return {
        (F(UC), "count"): {"nbHits": 18},
        (F(UC), f"facets:{SF}"): {"facets": {SF: {"motors": 18, UC: 18, TOY: 12, NIS: 4}}},
        (F(TOY), "count"): {"nbHits": 12},
        (F(TOY), f"facets:{SF}"): {"facets": {SF: {TOY: 12}}},   # no children
        (F(TOY), f"facets:{YF}"): {"facets": {YF: {"2020": 7, "2021": 4}}},
        (toy_y2020, "count"): {"nbHits": 7},
        (toy_y2021, "count"): {"nbHits": 4},
        (toy_ynone, "count"): {"nbHits": 1},
        (F(NIS), "count"): {"nbHits": 4},
        (uc_catchall, "count"): {"nbHits": 2},
        # retrieval pages (hits_per_page=5 in the tests)
        (F(NIS), "page0"): {"hits": _hits("n", 4), "nbPages": 1},
        (toy_y2020, "page0"): {"hits": _hits("t20-", 5), "nbPages": 2},
        (toy_y2020, "page1"): {"hits": _hits("t20b-", 2), "nbPages": 2},
        (toy_y2021, "page0"): {"hits": _hits("t21-", 4), "nbPages": 1},
        (toy_ynone, "page0"): {"hits": _hits("ty-", 1), "nbPages": 1},
        (uc_catchall, "page0"): {"hits": _hits("ca-", 2), "nbPages": 1},
    }


def test_plan_subdivides_slug_then_year_and_adds_catchalls():
    buckets, stats = walk.plan_buckets(FakeClient(_canned_tree()), UC, window=10)
    assert [(b.label, b.expected) for b in buckets] == [
        (NIS, 4),
        (f"{TOY}/y2020", 7),
        (f"{TOY}/y2021", 4),
        (f"{TOY}/y?", 1),
        (f"{UC}/[off-slug]", 2),
    ]
    assert stats.expected_root == 18
    assert stats.expected_buckets == 18
    assert stats.n_buckets == 5
    assert stats.truncated == []


def test_sweep_collects_everything_and_accounts_coverage():
    gen, stats = walk.sweep(FakeClient(_canned_tree()), UC, window=10, hits_per_page=5)
    hits = list(gen)
    assert len(hits) == 18
    assert stats.raw_collected == 18
    assert len(stats.unique_ids) == 18
    assert stats.coverage_pct == 100.0


def test_count_retries_with_facet_when_not_exhaustive():
    """Large filters return approximate nbHits (exhaustiveNbHits=false); adding a
    facet forces exact counting — proven live 2026-07-11 (43k approx vs 36 955 exact)."""
    canned = {
        (F(UC), "count"): {"nbHits": 43087, "exhaustiveNbHits": False},
        (F(UC), "facets:language"): {"nbHits": 36955, "exhaustiveNbHits": True,
                                     "facets": {"language": {"en": 32478, "ar": 4477}}},
    }
    assert walk._count(FakeClient(canned), F(UC)) == 36955


def test_unsplittable_bucket_is_flagged_never_dropped():
    canned = {
        (F(UC), "count"): {"nbHits": 12},
        (F(UC), f"facets:{SF}"): {"facets": {SF: {}}},
        (F(UC), f"facets:{YF}"): {"facets": {}},
        **_zero_price_bands(F(UC)),
        (f"{F(UC)} AND price >= 0 AND price < 25000", "count"): {"nbHits": 12},
    }
    buckets, stats = walk.plan_buckets(FakeClient(canned), UC, window=10)
    assert len(buckets) == 1 and buckets[0].expected == 12
    assert stats.truncated and "p0-25000" in stats.truncated[0]
