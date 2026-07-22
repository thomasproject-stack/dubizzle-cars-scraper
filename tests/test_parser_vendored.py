from pathlib import Path

from uae_cars_index.sources.dubizzle.detail import parse_listing
from uae_cars_index.sources.dubizzle.category_cards import list_category

FIX = Path(__file__).parent.parent / "fixtures"

# Real Dubizzle listing URLs end with ---<32 hex>/ ; that suffix is how the
# parser derives the stable listing id. list_category yields exactly these.
CANONICAL_URL = (
    "https://sharjah.dubizzle.com/motors/used-cars/toyota/camry/"
    "sample-motors-camry-2019---a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6/"
)


def test_parse_real_jsonld_listing():
    """The 256KB fixture is a real captured Dubizzle JSON-LD page (ItemPage >
    Offer > Vehicle > Offer). Assertions are the fixture's real content."""
    html = (FIX / "listing_jsonld_camry_2019.html").read_bytes()
    lst = parse_listing(html, CANONICAL_URL)
    assert lst is not None
    assert lst.id == "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6"
    assert lst.make == "Toyota"
    assert lst.model == "Camry"
    assert lst.year == 2019
    assert lst.price == 44900
    assert lst.mileage == 166000
    assert lst.fuel_type == "Petrol"
    assert lst.emirate == "Sharjah"
    # the parser also pulls the free-text description out of the JSON-LD payload
    assert lst.description and "SAMPLE MOTORS" in lst.description
    assert lst.body_type == "Sedan"
    assert lst.colour == "Beige"


def test_parse_extracts_seller_name():
    """The JSON-LD Offer carries offeredBy -> Organization name (the dealer)."""
    html = (FIX / "listing_jsonld_camry_2019.html").read_bytes()
    lst = parse_listing(html, CANONICAL_URL)
    assert lst.seller_name == "Sample Motors Showroom"


def test_parse_synthetic_next_data_listing():
    """listing_camry.html is the canonical __NEXT_DATA__ fixture — confirms the
    fallback (__NEXT_DATA__) parse path still works when JSON-LD is absent."""
    html = (FIX / "listing_camry.html").read_bytes()
    lst = parse_listing(html, "https://www.dubizzle.com/motors/used-cars/toyota/camry/abc/")
    assert lst is not None
    assert lst.title == "2023 Toyota Camry"
    assert lst.price == 85000


def test_list_category_returns_listing_urls():
    html = (FIX / "category_toyota_camry.html").read_bytes()
    urls = list_category(html)
    assert isinstance(urls, list) and urls
    # category parser may yield absolute or site-relative URLs; the sweep urljoins.
    assert all(isinstance(u, str) and (u.startswith("http") or u.startswith("/")) for u in urls)
