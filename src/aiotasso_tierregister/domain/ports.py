"""Small contracts implemented by the infrastructure layer."""

from __future__ import annotations

from typing import Protocol

from .models import MissingPetReport, SearchFilter, SearchPage


class ReportSource(Protocol):
    async def search_page(self, filters: SearchFilter, page_index: int) -> SearchPage:
        """Fetch a single validated results page."""

    async def get_report(self, snr: str) -> MissingPetReport:
        """Fetch a public notice by its stable identifier."""
