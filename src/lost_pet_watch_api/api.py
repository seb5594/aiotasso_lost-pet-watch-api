"""Public facade and composition root for the four-layer library."""

from __future__ import annotations

from datetime import date
from typing import Any, Optional

import aiohttp

from .application.reporting import reporting_links, sighting_draft, validate_identifier
from .application.search import SearchService, distance_km
from .domain.models import MissingPetReport, SearchFilter, SearchPage, SearchSnapshot
from .infrastructure.http import HttpTransport
from .infrastructure.source import WebsiteSource
from .infrastructure.urls import detail_url, search_url, validate_snr


class TassoClient:
    """Use an injected session in HA, or an async context manager elsewhere."""

    def __init__(
        self,
        session: Optional[aiohttp.ClientSession] = None,
        *,
        timeout: float = 20,
        min_interval: float = 2,
    ) -> None:
        self._transport = HttpTransport(session, timeout=timeout, min_interval=min_interval)
        self._source = WebsiteSource(self._transport)
        self._search = SearchService(self._source)

    async def __aenter__(self) -> TassoClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._transport.close()

    async def search_page(self, filters: SearchFilter, page_index: int = 0) -> SearchPage:
        return await self._source.search_page(filters, page_index)

    async def search_missing_pets(
        self, filters: SearchFilter, *, max_pages: int = 100, today: Optional[date] = None
    ) -> SearchSnapshot:
        return await self._search.search(filters, max_pages=max_pages, today=today)

    async def get_report(self, snr: str) -> MissingPetReport:
        return await self._source.get_report(snr)


def create_sighting_draft(snr: str, location_note: str, **kwargs: Any) -> dict[str, Any]:
    valid = validate_snr(snr)
    return {
        **sighting_draft(valid, location_note, **kwargs),
        "action_url": detail_url(valid),
        "reporting_links": get_reporting_links(valid),
    }


def get_reporting_links(snr: Optional[str] = None) -> dict[str, str]:
    """Return official assistance links, optionally including a validated notice."""
    return {**reporting_links(), **({"notice": detail_url(snr)} if snr is not None else {})}


__all__ = [
    "TassoClient",
    "create_sighting_draft",
    "get_reporting_links",
    "detail_url",
    "search_url",
    "validate_identifier",
    "validate_snr",
    "distance_km",
]
