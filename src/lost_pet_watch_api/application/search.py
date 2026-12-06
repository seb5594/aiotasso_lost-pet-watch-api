"""Collect complete search windows without hiding pagination failures."""

from __future__ import annotations

import math
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from ..domain.errors import TassoValidationError
from ..domain.models import MissingPetReport, SearchFilter, SearchSnapshot, SortOrder
from ..domain.ports import ReportSource


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two published coordinates."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    angle = math.sin((phi2 - phi1) / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * (
        math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 6371.0088 * 2 * math.asin(min(1, math.sqrt(angle)))


def filter_report(
    report: MissingPetReport, filters: SearchFilter, cutoff: Optional[date]
) -> Optional[MissingPetReport]:
    """Apply local filters without inventing an unknown distance or date."""
    if filters.require_image and not report.image_urls:
        return None
    if filters.require_location and not (report.loss_location or report.has_coordinates):
        return None
    if cutoff is not None and (report.loss_date is None or report.loss_date < cutoff):
        return None
    if filters.color and filters.color.casefold() not in (report.color or "").casefold():
        return None
    if filters.latitude is not None and filters.longitude is not None:
        if report.latitude is None or report.longitude is None:
            return report if filters.include_without_coordinates else None
        distance = distance_km(
            filters.latitude, filters.longitude, report.latitude, report.longitude
        )
        if distance > filters.radius_km:
            return None
        report = replace(report, distance_km=distance)
    return report


class SearchService:
    """Paginate a source and publish an explicit completeness result."""

    def __init__(self, source: ReportSource) -> None:
        self._source = source

    async def search(
        self, filters: SearchFilter, *, max_pages: int = 100, today: Optional[date] = None
    ) -> SearchSnapshot:
        if max_pages < 1:
            raise TassoValidationError("max_pages must be positive")
        now = datetime.now(timezone.utc)
        cutoff = (
            (today or now.date()) - timedelta(days=filters.max_age_days)
            if filters.max_age_days is not None
            else None
        )
        query = replace(filters, sort=SortOrder.LOST) if cutoff else filters
        reports: dict[str, MissingPetReport] = {}
        visited: set[int] = set()
        seen_ids: set[str] = set()
        fingerprints: set[tuple[str, ...]] = set()
        index, total = 0, 0
        previous_date: Optional[date] = None
        complete, reason = False, "page_limit"
        first_ids: tuple[str, ...] = ()
        for _ in range(max_pages):
            page = await self._source.search_page(query, index)
            ids = tuple(report.snr for report in page.reports)
            if visited and (page.total_count != total or (ids and ids in fingerprints)):
                reason = "results_changed" if page.total_count != total else "repeated_page"
                break
            if len(set(ids)) != len(ids) or seen_ids.intersection(ids):
                reason = "duplicate_notice"
                break
            seen_ids.update(ids)
            if not visited:
                total, first_ids = page.total_count, ids
            visited.add(index)
            fingerprints.add(ids)
            dates = [report.loss_date for report in page.reports]
            if cutoff:
                for loss_date in dates:
                    if loss_date is not None:
                        if previous_date is not None and loss_date > previous_date:
                            reason = "unexpected_sort_order"
                            break
                        previous_date = loss_date
                if reason == "unexpected_sort_order":
                    break
            for report in page.reports:
                match = filter_report(report, filters, cutoff)
                if match is not None:
                    reports[match.snr] = match
            outside_window = bool(cutoff and dates) and all(
                value is not None and cutoff is not None and value < cutoff for value in dates
            )
            if page.next_page is None or outside_window:
                complete, reason = True, ""
                break
            if page.next_page in visited or page.next_page != index + 1:
                reason = "pagination_loop"
                break
            index = page.next_page
        # Offset pagination has no snapshot token. Detect a moving first page before removals.
        if complete and len(visited) > 1:
            check = await self._source.search_page(query, 0)
            if check.total_count != total or tuple(r.snr for r in check.reports) != first_ids:
                complete, reason = False, "results_changed"
        return SearchSnapshot(
            tuple(reports.values()), now, total, complete, len(visited), reason or None
        )
