"""list_category_cards: extract full price FACTS from category-page cards.

One category fetch yields ~25 cards with make/model/year/mileage/price —
no per-listing detail fetch. These tests pin the __NEXT_DATA__ hit shape
confirmed live (details[key].en.value, price, location_list.en, the
---<32hex> url suffix used as the stable id).
"""
import json

from uae_cars_index.sources.dubizzle.category_cards import list_category_cards


def _spec(value):
    return {"en": {"label": "x", "value": value}, "ar": {"value": value}}


def _hit(uuid, make, model, year, km, price, *, url=None, emirate="Dubai", trim="Luxury"):
    return {
        "id": 100,
        "uuid": uuid,
        "price": price,
        "name": {"en": f"{make} {model} {year}", "ar": "x"},
        "absolute_url": url
        or f"https://dubai.dubizzle.com/motors/used-cars/x/y/ad---{uuid}/",
        "location_list": {"en": ["UAE", emirate, "Tecom"], "ar": ["x", "y"]},
        "details": {
            "Make": _spec(make),
            "Model": _spec(model),
            "Year": _spec(year),
            "Kilometers": _spec(km),
            "Motors Trim": _spec(trim),
            "Fuel Type": _spec("Petrol"),
            "Transmission Type": _spec("Automatic"),
        },
    }


def _page(hits):
    payload = {
        "props": {
            "pageProps": {
                "reduxWrapperActionsGIPP": [
                    {
                        "type": "listings/fetchListingDataForQuery/fulfilled",
                        "payload": {"hits": hits},
                    }
                ]
            }
        }
    }
    return (
        b'<html><head><script id="__NEXT_DATA__" type="application/json">'
        + json.dumps(payload).encode("utf-8")
        + b"</script></head><body></body></html>"
    )


def test_extracts_full_facts_from_cards():
    html = _page([
        _hit("a" * 32, "Toyota", "Camry", 2020, 55000, 70000),
        _hit("b" * 32, "Nissan", "Patrol", 2019, 90000, 130000, emirate="Sharjah"),
    ])
    cards = list_category_cards(html)
    assert len(cards) == 2

    c = cards[0]
    assert c["external_id"] == "dubizzle:" + "a" * 32  # from the ---<32hex> suffix
    assert c["make"] == "Toyota"
    assert c["model"] == "Camry"
    assert c["year"] == 2020
    assert c["mileage_km"] == 55000
    assert c["price_aed"] == 70000
    assert c["emirate"] == "Dubai"
    assert c["trim"] == "Luxury"
    assert cards[1]["emirate"] == "Sharjah"


def test_skips_cards_without_make_model_or_price():
    bad_no_price = _hit("c" * 32, "Toyota", "Camry", 2020, 55000, None)
    bad_no_make = _hit("d" * 32, "Toyota", "Camry", 2020, 55000, 70000)
    del bad_no_make["details"]["Make"]
    good = _hit("e" * 32, "Honda", "Accord", 2021, 30000, 80000)
    cards = list_category_cards(_page([bad_no_price, bad_no_make, good]))
    assert len(cards) == 1
    assert cards[0]["make"] == "Honda"


def test_coerces_string_numbers():
    h = _hit("f" * 32, "Ford", "Edge", 2012, "156,000", 13000)
    cards = list_category_cards(_page([h]))
    assert cards[0]["mileage_km"] == 156000


def test_empty_on_garbage():
    assert list_category_cards(b"<html></html>") == []
    assert list_category_cards(b"not html") == []


def test_falls_back_to_uuid_when_no_url_suffix():
    h = _hit("g" * 32, "Kia", "Sportage", 2022, 20000, 60000,
             url="https://dubizzle.com/s/SHORT")
    cards = list_category_cards(_page([h]))
    assert cards[0]["external_id"] == "dubizzle:" + "g" * 32
