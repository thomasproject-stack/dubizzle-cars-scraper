"""Parsers for Dubizzle listing pages.

Dubizzle migrated detail pages from a server-side rendered Next.js bundle
(`<script id="__NEXT_DATA__">`) to JSON-LD structured data
(`<script type="application/ld+json">` schema.org/ItemPage). The parser tries
JSON-LD first because it is the current shape; the legacy NEXT_DATA path
remains as a fallback so older fixtures and any pages that still ship the
old bundle keep working.

DORMANT fallback (ADR-0001): JSON-LD detail parsing, only used if the Algolia
key rotates and browser egress is revived.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from html import unescape
from typing import Any
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from selectolax.parser import HTMLParser

from uae_cars_index.sources.dubizzle.models import Listing

# Trailing 32-char hex listing id Dubizzle appends after a `---` separator.
_LISTING_ID_RE = re.compile(r"---([0-9a-f]{32})/?$", re.IGNORECASE)
_EMIRATE_RE = re.compile(
    r"\b(Dubai|Abu Dhabi|Sharjah|Ajman|Fujairah|Ras Al Khaimah|Umm Al Quwain)\b",
    re.IGNORECASE,
)
_CSS_URL_RE = re.compile(r"url\((?P<quote>['\"]?)(?P<url>.*?)(?P=quote)\)")
_IMAGE_EXTENSION_RE = re.compile(r"\.(?:avif|jpe?g|png|webp)$", re.IGNORECASE)
_EMBEDDED_IMAGE_URL_RE = re.compile(
    r"(?:https?:)?//(?:[^\\\"'\s<>]+?\.(?:avif|jpe?g|png|webp)"
    r"|(?:dbz-images|images|dbz-monolith-media)\.dubizzle\.com/[^\\\"'\s<>]+)"
    r"(?:\?[^\\\"'\s<>]*)?",
    re.IGNORECASE,
)
_MAX_IMAGES = 16
_NON_LISTING_IMAGE_PATH_MARKERS = (
    "/assets/",
    "/static/",
    "/icons/",
    "/logos/",
    "/profiles/",
)
_IMAGE_META_KEYS = {
    "og:image",
    "og:image:url",
    "og:image:secure_url",
    "twitter:image",
    "twitter:image:src",
    "image",
    "thumbnail",
    "thumbnailurl",
}
_IMAGE_ATTRS = (
    "src",
    "data-src",
    "data-lazy",
    "data-lazy-src",
    "data-original",
    "data-original-src",
    "data-ng-src",
    "data-url",
    "data-image",
    "data-image-url",
    "data-background-image",
    "data-bg",
    "data-full-src",
    "data-full",
    "data-large",
    "data-large-src",
    "data-thumb",
    "data-thumbnail",
    "data-zoom-image",
    "poster",
)
_IMAGE_PROXY_QUERY_KEYS = (
    "url",
    "src",
    "image",
    "image_url",
    "imageUrl",
    "href",
)
_GALLERY_CONTEXT_MARKERS = (
    "gallery",
    "carousel",
    "photo",
    "image",
    "media",
    "slider",
    "swiper",
    "keen-slider",
    "slick",
    "splide",
)


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        digits = "".join(char for char in value if char.isdigit())
        if digits:
            return int(digits)
    return None


def _as_str(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return str(value)


def _listing_id_from_url(url: str) -> str | None:
    m = _LISTING_ID_RE.search(urlparse(url).path)
    return m.group(1) if m else None


def _listing_id_from_json_ld(
    url: str,
    *objects: dict[str, object],
) -> str | None:
    """Prefer Dubizzle's URL hash, then schema IDs from JSON-LD objects."""
    url_id = _listing_id_from_url(url)
    if url_id:
        return url_id

    for obj in objects:
        for key in ("sku", "productID", "productId", "identifier", "@id"):
            value = _as_str(obj.get(key))
            if value:
                return value.rsplit("/", 1)[-1]
    return None


def _emirate_from_text(*candidates: str | None) -> str | None:
    for text in candidates:
        if not text:
            continue
        m = _EMIRATE_RE.search(text)
        if m:
            return m.group(1).title()
    return None


def _iter_image_values(value: object) -> list[str]:
    """Flatten schema/API image fields into URL-like strings."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        list_urls: list[str] = []
        for item in value:
            list_urls.extend(_iter_image_values(item))
        return list_urls
    if isinstance(value, dict):
        dict_urls: list[str] = []
        for key in (
            "image",
            "images",
            "photo",
            "photos",
            "picture",
            "pictures",
            "url",
            "contentUrl",
            "src",
            "href",
            "@id",
            "content",
            "thumbnail",
            "thumbnailUrl",
            "thumbnail_url",
            "thumb",
            "thumbUrl",
            "thumb_url",
            "imageUrl",
            "image_url",
            "imageUrls",
            "image_urls",
            "cdnUrl",
            "cdn_url",
            "secureUrl",
            "secure_url",
            "displayUrl",
            "display_url",
            "mainImage",
            "main_image",
            "main",
            "original",
            "originalUrl",
            "original_url",
            "large",
            "largeUrl",
            "large_url",
            "preview",
            "previewUrl",
            "preview_url",
            "file",
            "fileUrl",
            "file_url",
            "full",
            "fullUrl",
            "full_url",
        ):
            dict_urls.extend(_iter_image_values(value.get(key)))
        return dict_urls
    return []


def _json_ld_type_is(value: object, expected: str) -> bool:
    if isinstance(value, str):
        return value.lower() == expected.lower()
    if isinstance(value, list):
        return any(_json_ld_type_is(item, expected) for item in value)
    return False


def _iter_json_ld_objects(value: object) -> list[dict[str, object]]:
    """Flatten JSON-LD arrays and @graph containers into dict objects."""
    if isinstance(value, list):
        objects: list[dict[str, object]] = []
        for item in value:
            objects.extend(_iter_json_ld_objects(item))
        return objects
    if not isinstance(value, dict):
        return []

    objects = [value]
    graph = value.get("@graph")
    if isinstance(graph, list):
        objects.extend(_iter_json_ld_objects(graph))
    return objects


def _is_imageish_key(key: object) -> bool:
    key_l = str(key).lower()
    return (
        "image" in key_l
        or "photo" in key_l
        or "picture" in key_l
        or "thumbnail" in key_l
        or "thumb" in key_l
        or "preview" in key_l
        or key_l
        in {
            "gallery",
            "media",
            "assets",
            "url",
            "src",
            "href",
            "contenturl",
            "content",
            "secureurl",
            "displayurl",
            "main",
            "mainimage",
            "original",
            "large",
            "full",
            "file",
            "path",
            "cdnurl",
            "cdn_url",
        }
    )


def _iter_nested_image_values(value: object, *, inside_image: bool = False) -> list[str]:
    """Find image-like values in nested frontend data blobs."""
    if isinstance(value, str):
        return [value] if inside_image else []
    if isinstance(value, list):
        list_urls: list[str] = []
        for item in value:
            list_urls.extend(_iter_nested_image_values(item, inside_image=inside_image))
        return list_urls
    if isinstance(value, dict):
        dict_urls: list[str] = []
        for key, nested in value.items():
            nested_is_image = inside_image or _is_imageish_key(key)
            if nested_is_image or isinstance(nested, (dict, list)):
                dict_urls.extend(_iter_nested_image_values(nested, inside_image=nested_is_image))
        return dict_urls
    return []


def _srcset_urls(value: str | None) -> list[str]:
    if not value:
        return []
    urls: list[str] = []
    for candidate in value.split(","):
        candidate = candidate.strip()
        if candidate:
            urls.append(candidate.split(None, 1)[0])
    return urls


def _decode_url_escapes(value: str) -> str:
    text = unescape(value)
    for _ in range(3):
        decoded = (
            text.replace("\\/", "/")
            .replace("\\u002F", "/")
            .replace("\\u002f", "/")
            .replace("\\u003A", ":")
            .replace("\\u003a", ":")
            .replace("\\u003F", "?")
            .replace("\\u003f", "?")
            .replace("\\u0026", "&")
            .replace("\\u003D", "=")
            .replace("\\u003d", "=")
        )
        if decoded == text:
            break
        text = decoded
    if text.lower().startswith(("http%3a", "https%3a", "%2f")):
        text = unquote(text)
    return text


def _is_dubizzle_host(host: str) -> bool:
    host = host.split("@")[-1].split(":", 1)[0].lower()
    return host == "dubizzle.com" or host.endswith(".dubizzle.com")


def _is_dubizzle_listing_media(host: str, path: str) -> bool:
    if not _is_dubizzle_host(host):
        return False
    return (
        "dbz-images.dubizzle.com" in host
        or "images.dubizzle.com" in host
        or "dbz-monolith-media.dubizzle.com" in host
        or "/images/" in path
        or "/v1/files/" in path
        or _IMAGE_EXTENSION_RE.search(path) is not None
    )


def _looks_like_image_url(host: str, path: str) -> bool:
    if _is_dubizzle_listing_media(host, path):
        return True
    return _IMAGE_EXTENSION_RE.search(path) is not None


def _normalise_image_url(
    value: str,
    base_url: str,
    *,
    allow_external_image: bool = False,
    trust_image_context: bool = False,
    _depth: int = 0,
) -> str | None:
    if _depth > 3:
        return None
    url = _decode_url_escapes(value).strip().strip("'\"").rstrip("\\,);]}")
    if not url:
        return None
    if url.startswith("//"):
        url = f"https:{url}"
    url = urljoin(base_url, url)
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None

    if "/_next/image" in parsed.path:
        nested = parse_qs(parsed.query).get("url", [])
        if nested:
            return _normalise_image_url(
                nested[0],
                base_url,
                allow_external_image=allow_external_image,
                trust_image_context=trust_image_context,
                _depth=_depth + 1,
            )

    host = (parsed.hostname or parsed.netloc).lower()
    path = parsed.path.lower()
    if "static.dubizzle.com" in host and not allow_external_image:
        return None
    if any(marker in path for marker in _NON_LISTING_IMAGE_PATH_MARKERS):
        return None
    if "logo" in path or "placeholder" in path:
        return None

    if _is_dubizzle_listing_media(host, path):
        return url
    if allow_external_image and _looks_like_image_url(host, path):
        return url
    if allow_external_image and trust_image_context:
        return url
    for key in _IMAGE_PROXY_QUERY_KEYS:
        for nested_value in parse_qs(parsed.query).get(key, []):
            nested_url = _normalise_image_url(
                nested_value,
                base_url,
                allow_external_image=allow_external_image,
                trust_image_context=trust_image_context,
                _depth=_depth + 1,
            )
            if nested_url is not None:
                return nested_url
    return None


def _image_seen_key(url: str) -> str:
    parsed = urlparse(url)
    if _is_dubizzle_host((parsed.hostname or parsed.netloc).lower()):
        return parsed._replace(query="", fragment="").geturl()
    return url


def _append_image(
    candidates: list[str],
    seen: set[str],
    value: str | None,
    base_url: str,
    *,
    allow_external_image: bool = False,
    trust_image_context: bool = False,
) -> None:
    if value is None:
        return
    url = _normalise_image_url(
        value,
        base_url,
        allow_external_image=allow_external_image,
        trust_image_context=trust_image_context,
    )
    if url is None:
        return
    seen_key = _image_seen_key(url)
    if seen_key in seen:
        return
    seen.add(seen_key)
    candidates.append(url)


def _has_gallery_context(node: Any) -> bool:
    current = node
    while current is not None and getattr(current, "tag", None) != "-undef":
        attrs = getattr(current, "attributes", {}) or {}
        context = " ".join(
            str(attrs.get(key) or "")
            for key in (
                "data-testid",
                "data-test-id",
                "data-fnid",
                "id",
                "class",
                "aria-label",
                "alt",
                "title",
            )
        ).lower()
        if any(marker in context for marker in _GALLERY_CONTEXT_MARKERS):
            return True
        current = getattr(current, "parent", None)
    return False


def _extract_dom_images(tree: HTMLParser, url: str) -> list[str]:
    images: list[str] = []
    seen: set[str] = set()

    for node in tree.css("meta[content]"):
        attrs = node.attributes
        keys = (
            attrs.get("property"),
            attrs.get("name"),
            attrs.get("itemprop"),
        )
        if any((key or "").strip().lower() in _IMAGE_META_KEYS for key in keys):
            _append_image(
                images,
                seen,
                node.attributes.get("content"),
                url,
                allow_external_image=True,
                trust_image_context=True,
            )

    for node in tree.css("link[as], link[rel][href], link[imagesrc], link[imagesrcset]"):
        attrs = node.attributes
        rel_tokens = set((attrs.get("rel") or "").strip().lower().split())
        if (attrs.get("as") or "").strip().lower() == "image" or "image_src" in rel_tokens:
            _append_image(
                images,
                seen,
                attrs.get("href"),
                url,
                allow_external_image=True,
                trust_image_context=True,
            )
            _append_image(
                images,
                seen,
                attrs.get("imagesrc"),
                url,
                allow_external_image=True,
                trust_image_context=True,
            )
            for srcset_url in _srcset_urls(attrs.get("imagesrcset")):
                _append_image(
                    images,
                    seen,
                    srcset_url,
                    url,
                    allow_external_image=True,
                    trust_image_context=True,
                )

    for node in tree.css("img"):
        attrs = node.attributes
        allow_external = _has_gallery_context(node)
        for attr in _IMAGE_ATTRS:
            _append_image(
                images,
                seen,
                attrs.get(attr),
                url,
                allow_external_image=allow_external,
                trust_image_context=allow_external,
            )
        for srcset_attr in ("srcset", "data-srcset", "data-lazy-srcset", "data-original-srcset"):
            for srcset_url in _srcset_urls(attrs.get(srcset_attr)):
                _append_image(
                    images,
                    seen,
                    srcset_url,
                    url,
                    allow_external_image=allow_external,
                    trust_image_context=allow_external,
                )

    for node in tree.css("source"):
        attrs = node.attributes
        allow_external = _has_gallery_context(node)
        _append_image(
            images,
            seen,
            attrs.get("src"),
            url,
            allow_external_image=allow_external,
            trust_image_context=allow_external,
        )
        for srcset_attr in ("srcset", "data-srcset", "data-lazy-srcset", "data-original-srcset"):
            for srcset_url in _srcset_urls(attrs.get(srcset_attr)):
                _append_image(
                    images,
                    seen,
                    srcset_url,
                    url,
                    allow_external_image=allow_external,
                    trust_image_context=allow_external,
                )

    for node in tree.css("[style]"):
        style = node.attributes.get("style") or ""
        for match in _CSS_URL_RE.finditer(style):
            _append_image(
                images,
                seen,
                match.group("url"),
                url,
                allow_external_image=_has_gallery_context(node),
                trust_image_context=_has_gallery_context(node),
            )

    return images


def _extract_json_ld_images(tree: HTMLParser, url: str) -> list[str]:
    images: list[str] = []
    seen: set[str] = set()

    for node in tree.css('script[type*="ld+json"]'):
        try:
            data = json.loads(node.text() or "")
        except json.JSONDecodeError:
            continue
        for entry in _iter_json_ld_objects(data):
            main = entry.get("mainEntity")
            if isinstance(main, dict):
                if isinstance(main.get("itemOffered"), dict):
                    for value in _iter_image_values(main["itemOffered"]):
                        _append_image(images, seen, value, url, allow_external_image=True)
                for value in _iter_image_values(main):
                    _append_image(images, seen, value, url, allow_external_image=True)
            for value in _iter_image_values(entry):
                _append_image(images, seen, value, url, allow_external_image=True)

    return images


def _extract_next_data_images(tree: HTMLParser, url: str) -> list[str]:
    script = tree.css_first("script#__NEXT_DATA__")
    if script is None:
        return []
    try:
        data = json.loads(script.text() or "")
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    images: list[str] = []
    seen: set[str] = set()

    listing = ((data.get("props") or {}).get("pageProps") or {}).get("listing") or {}
    if isinstance(listing, dict):
        for key in ("photos", "images", "image", "gallery", "media"):
            for value in _iter_nested_image_values(listing.get(key), inside_image=True):
                _append_image(images, seen, value, url, allow_external_image=True)

    for value in _iter_nested_image_values(data):
        _append_image(images, seen, value, url, allow_external_image=True)

    return images


def _extract_embedded_image_urls(tree: HTMLParser, url: str) -> list[str]:
    images: list[str] = []
    seen: set[str] = set()

    for node in tree.css("script"):
        for match in _EMBEDDED_IMAGE_URL_RE.finditer(_decode_url_escapes(node.text() or "")):
            _append_image(images, seen, match.group(0), url)

    return images


def _extract_images(html: bytes, url: str) -> list[str]:
    try:
        tree = HTMLParser(html)
        images: list[str] = []
        seen: set[str] = set()
        for source_images in (
            _extract_dom_images(tree, url),
            _extract_json_ld_images(tree, url),
            _extract_next_data_images(tree, url),
            _extract_embedded_image_urls(tree, url),
        ):
            for value in source_images:
                _append_image(
                    images,
                    seen,
                    value,
                    url,
                    allow_external_image=True,
                    trust_image_context=True,
                )
                if len(images) >= _MAX_IMAGES:
                    return images
        return images
    except Exception:
        return []


def _from_json_ld(html: bytes, url: str) -> Listing | None:
    """Primary: parse the schema.org/ItemPage JSON-LD block."""
    tree = HTMLParser(html)
    nodes = tree.css('script[type*="ld+json"]')
    for node in nodes:
        try:
            data = json.loads(node.text() or "")
        except json.JSONDecodeError:
            continue
        for entry in _iter_json_ld_objects(data):
            if not _json_ld_type_is(entry.get("@type"), "ItemPage"):
                continue
            main = entry.get("mainEntity") or {}
            if not isinstance(main, dict):
                continue
            # Schema variants seen in the wild:
            #   ItemPage > mainEntity (Offer) > itemOffered (Vehicle) > offers (Offer w/ price)
            #   ItemPage > mainEntity (Vehicle)                       > offers (Offer w/ price)
            vehicle: object = (
                main if _json_ld_type_is(main.get("@type"), "Vehicle") else main.get("itemOffered")
            )
            if not isinstance(vehicle, dict):
                continue
            offers = vehicle.get("offers") or (
                main if _json_ld_type_is(main.get("@type"), "Offer") else {}
            )

            listing_id = _listing_id_from_json_ld(url, vehicle, main, entry)
            title = _as_str(vehicle.get("name") or entry.get("name"))
            if not listing_id or not title:
                continue

            brand = vehicle.get("brand") or {}
            brand_name = brand.get("name") if isinstance(brand, dict) else brand

            mileage_node = vehicle.get("mileageFromOdometer") or {}
            mileage_val = (
                mileage_node.get("value") if isinstance(mileage_node, dict) else mileage_node
            )

            engine = vehicle.get("vehicleEngine") or {}
            fuel = engine.get("fuelType") if isinstance(engine, dict) else None

            area = offers.get("areaServed") if isinstance(offers, dict) else None
            emirate = _emirate_from_text(area, _as_str(entry.get("description")))

            seller_name = None
            if isinstance(offers, dict):
                seller = offers.get("offeredBy") or offers.get("seller")
                if isinstance(seller, dict):
                    seller_name = _as_str(seller.get("name"))
                elif isinstance(seller, str):
                    seller_name = seller

            return Listing(
                id=listing_id,
                title=title,
                price=_as_int(offers.get("price") if isinstance(offers, dict) else None),
                make=_as_str(brand_name),
                model=_as_str(vehicle.get("model")),
                year=_as_int(vehicle.get("vehicleModelDate") or vehicle.get("modelDate")),
                mileage=_as_int(mileage_val),
                fuel_type=_as_str(fuel),
                transmission=_as_str(vehicle.get("vehicleTransmission")),
                emirate=emirate,
                url=url,
                fetched_at=datetime.now(UTC),
                body_type=_as_str(vehicle.get("bodyType")),
                colour=_as_str(vehicle.get("color") or vehicle.get("vehicleInteriorColor")),
                description=_as_str(vehicle.get("description") or entry.get("description")),
                seller_name=seller_name,
            )
    return None


def _from_next_data(html: bytes, url: str) -> Listing | None:
    """Legacy fallback: <script id="__NEXT_DATA__"> bundle."""
    tree = HTMLParser(html)
    script = tree.css_first("script#__NEXT_DATA__")
    if script is None:
        return None
    data = json.loads(script.text())
    listing = data["props"]["pageProps"]["listing"]
    if not isinstance(listing, dict):
        return None

    details = listing.get("details") or {}
    location = listing.get("location") or {}
    if not isinstance(details, dict) or not isinstance(location, dict):
        return None

    listing_id = _as_str(listing.get("id"))
    title = _as_str(listing.get("title"))
    if not listing_id or not title:
        return None

    return Listing(
        id=listing_id,
        title=title,
        price=_as_int(listing.get("price")),
        make=_as_str(details.get("make") or listing.get("make")),
        model=_as_str(details.get("model") or listing.get("model")),
        year=_as_int(details.get("year") or listing.get("year")),
        mileage=_as_int(details.get("mileage") or listing.get("mileage")),
        fuel_type=_as_str(details.get("fuel_type") or listing.get("fuel_type")),
        transmission=_as_str(details.get("transmission") or listing.get("transmission")),
        emirate=_as_str(location.get("emirate") or listing.get("emirate")),
        url=url,
        fetched_at=datetime.now(UTC),
    )


def parse_listing(
    html: bytes,
    url: str | None = None,
    *,
    source_url: str | None = None,
) -> Listing | None:
    """Extract a Listing. Tries JSON-LD first, then __NEXT_DATA__ fallback."""
    url = url or source_url
    if not url:
        return None
    try:
        listing = _from_json_ld(html, url)
        if listing is not None:
            listing.images = _extract_images(html, url)
            return listing
        listing = _from_next_data(html, url)
        if listing is not None:
            listing.images = _extract_images(html, url)
        return listing
    except Exception:
        return None
