"""Data models for scraped Dubizzle listings."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Listing:
    id: str
    title: str
    price: int | None
    make: str | None
    model: str | None
    year: int | None
    mileage: int | None
    fuel_type: str | None
    transmission: str | None
    emirate: str | None
    url: str
    fetched_at: datetime
    # Optional structured extras when the source surfaces them (JSON-LD image
    # arrays, body type, color, etc.). Stored verbatim in raw_json for downstream use.
    images: list[str] = field(default_factory=list)
    body_type: str | None = None
    colour: str | None = None
    description: str | None = None
    # Seller/organisation name from the offer (e.g. JSON-LD offers.offeredBy.name).
    # Used downstream to classify dealer vs private. None when the page omits it.
    seller_name: str | None = None

    @property
    def photos(self) -> list[str]:
        return self.images

    @photos.setter
    def photos(self, value: list[str]) -> None:
        self.images = value
