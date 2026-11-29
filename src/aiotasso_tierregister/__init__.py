"""Asynchronous access to public TASSO e.V. missing-pet notices."""

from .api import (
    TassoClient,
    create_sighting_draft,
    detail_url,
    distance_km,
    get_reporting_links,
    search_url,
    validate_identifier,
    validate_snr,
)
from .domain.errors import (
    TassoConnectionError,
    TassoError,
    TassoNotFoundError,
    TassoParseError,
    TassoRateLimitError,
    TassoTimeoutError,
    TassoValidationError,
)
from .domain.models import (
    MissingPetReport,
    SearchFilter,
    SearchPage,
    SearchSnapshot,
    SortOrder,
    Species,
)

__all__ = [
    "TassoClient",
    "MissingPetReport",
    "SearchFilter",
    "SearchPage",
    "SearchSnapshot",
    "SortOrder",
    "Species",
    "TassoError",
    "TassoConnectionError",
    "TassoNotFoundError",
    "TassoParseError",
    "TassoRateLimitError",
    "TassoTimeoutError",
    "TassoValidationError",
    "create_sighting_draft",
    "detail_url",
    "distance_km",
    "get_reporting_links",
    "search_url",
    "validate_identifier",
    "validate_snr",
]
