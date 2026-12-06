"""Website source implementing the application's ReportSource contract."""

from __future__ import annotations

import time

from ..domain.models import MissingPetReport, SearchFilter, SearchPage
from .http import HttpTransport
from .parser import HtmlParser
from .urls import detail_url, search_url, validate_snr


class WebsiteSource:
    def __init__(self, transport: HttpTransport) -> None:
        self.transport = transport
        self._parser = HtmlParser()
        self._cache: dict[str, tuple[float, MissingPetReport]] = {}

    async def search_page(self, filters: SearchFilter, page_index: int = 0) -> SearchPage:
        text, url = await self.transport.get(search_url(filters, page_index))
        return self._parser.search_page(text, url, page_index)

    async def get_report(self, snr: str) -> MissingPetReport:
        snr = validate_snr(snr)
        now = time.monotonic()
        self._cache = {key: item for key, item in self._cache.items() if item[0] > now}
        if snr in self._cache:
            return self._cache[snr][1]
        text, url = await self.transport.get(detail_url(snr))
        report = self._parser.report(text, url, snr)
        if len(self._cache) >= 1000:
            del self._cache[next(iter(self._cache))]
        self._cache[snr] = now + 86400, report
        return report
