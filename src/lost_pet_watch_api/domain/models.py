"""Immutable public values; dates retain their meaning as calendar dates."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any, Optional, Tuple

from .errors import TassoValidationError


class Species(str, Enum):
    ALL = ""
    DOG = "1"
    CAT = "2"
    OTHER = "SONSTIGE"


class SortOrder(str, Enum):
    CREATED = "4"
    LOST = "12"
    DISTANCE = "18"


@dataclass(frozen=True)
class SearchFilter:
    """Public search options, independent of the website's query spelling."""

    latitude: Optional[float] = None
    longitude: Optional[float] = None
    radius_km: int = 20
    postal_code_or_city: str = ""
    country: int = 1
    species: Species = Species.ALL
    breed: str = ""
    sex: str = ""
    color: str = ""
    require_image: bool = True
    require_location: bool = True
    include_without_coordinates: bool = True
    with_chip: bool = False
    with_tattoo: bool = False
    without_identification: bool = False
    only_without_coordinates: bool = False
    transponder: str = ""
    max_age_days: Optional[int] = None
    sort: SortOrder = SortOrder.CREATED

    def __post_init__(self) -> None:
        if (self.latitude is None) != (self.longitude is None):
            raise TassoValidationError("Latitude and longitude must be supplied together")
        if self.latitude is not None and self.longitude is not None:
            if not valid_coordinates(self.latitude, self.longitude):
                raise TassoValidationError("Coordinates are outside their valid ranges")
        if self.radius_km not in range(5, 101, 5):
            raise TassoValidationError("Radius must be 5–100 km, in steps of 5")
        if self.country not in (1, -1) or self.sex not in ("", "2", "3"):
            raise TassoValidationError("Invalid country or sex filter")
        if not isinstance(self.species, Species) or not isinstance(self.sort, SortOrder):
            raise TassoValidationError("Unknown species or sort order")
        if self.max_age_days is not None and self.max_age_days <= 0:
            raise TassoValidationError("The age limit must be positive or None")
        if self.transponder and (
            not self.transponder.isascii()
            or not self.transponder.isdigit()
            or len(self.transponder) not in (10, 12, 15)
        ):
            raise TassoValidationError("Invalid transponder format")


def valid_coordinates(latitude: float, longitude: float) -> bool:
    """Reject missing-value sentinels, infinities and out-of-range coordinates."""
    return (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    )


@dataclass(frozen=True)
class MissingPetReport:
    snr: str
    name: str
    species: str
    detail_url: str
    breed: Optional[str] = None
    sex: Optional[str] = None
    color: Optional[str] = None
    birth_date_text: Optional[str] = None
    special_features: Optional[str] = None
    description: Optional[str] = None
    loss_date: Optional[date] = None
    loss_location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    distance_km: Optional[float] = None
    image_urls: Tuple[str, ...] = ()
    marking_hint: Optional[str] = None
    poster_url: Optional[str] = None

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def primary_image_url(self) -> Optional[str]:
        return self.image_urls[0] if self.image_urls else None

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-safe data suitable for automations and storage."""
        result = asdict(self)
        result["loss_date"] = self.loss_date.isoformat() if self.loss_date else None
        result["image_urls"] = list(self.image_urls)
        result["primary_image_url"] = self.primary_image_url
        return result


@dataclass(frozen=True)
class SearchPage:
    reports: Tuple[MissingPetReport, ...]
    page_index: int
    next_page: Optional[int]
    total_count: int
    source_url: str


@dataclass(frozen=True)
class SearchSnapshot:
    reports: Tuple[MissingPetReport, ...]
    fetched_at: datetime
    total_count: int
    complete: bool
    pages_fetched: int
    incomplete_reason: Optional[str] = None
