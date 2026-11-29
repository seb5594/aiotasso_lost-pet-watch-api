"""Search windows remain complete, deduplicated and honest about failures."""

from dataclasses import replace
from datetime import date
from unittest.mock import AsyncMock

import pytest

from aiotasso_tierregister import MissingPetReport, SearchFilter, SearchPage, Species
from aiotasso_tierregister.application.search import SearchService, distance_km, filter_report
from aiotasso_tierregister.domain.errors import TassoValidationError

TODAY = date(2026, 11, 28)
PET = MissingPetReport(
    "S1000001",
    "Example",
    "Katze",
    "https://www.tasso.net/",
    loss_date=TODAY,
    loss_location="Exampletown",
    image_urls=("image",),
)


def page(reports, index=0, next_page=None, total=None):
    return SearchPage(
        tuple(reports),
        index,
        next_page,
        total if total is not None else len(reports),
        "https://www.tasso.net/",
    )


@pytest.mark.asyncio
async def test_date_window_follows_pages_and_checks_first_page():
    first = page([PET], next_page=1, total=3)
    old = replace(PET, snr="S1000002", loss_date=date(2020, 1, 1))
    source = AsyncMock()
    source.search_page.side_effect = [first, page([old], 1, 2, 3), first]
    result = await SearchService(source).search(SearchFilter(max_age_days=90), today=TODAY)
    assert result.complete and result.reports == (PET,) and result.total_count == 3
    assert source.search_page.call_count == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind",
    [
        "page_limit",
        "pagination_loop",
        "repeated_page",
        "results_changed",
        "unexpected_sort_order",
        "changed_first",
    ],
)
async def test_incomplete_snapshots(kind):
    source = AsyncMock()
    first = page([PET], next_page=1, total=2)
    second_pet = replace(PET, snr="S1000002", loss_date=date(2026, 11, 27))
    second = page([second_pet], 1, None, 2)
    responses = [first, second, first]
    if kind == "pagination_loop":
        responses[1] = replace(second, next_page=1)
    elif kind == "repeated_page":
        responses[1] = replace(second, reports=(PET,))
    elif kind == "results_changed":
        responses[1] = replace(second, total_count=3)
    elif kind == "unexpected_sort_order":
        responses[1] = replace(second, reports=(replace(second_pet, loss_date=date(2027, 1, 1)),))
    elif kind == "changed_first":
        responses[2] = replace(first, reports=(second_pet,))
    source.search_page.side_effect = responses
    result = await SearchService(source).search(
        SearchFilter(max_age_days=90), max_pages=1 if kind == "page_limit" else 5, today=TODAY
    )
    assert not result.complete
    assert result.incomplete_reason == ("results_changed" if kind == "changed_first" else kind)


@pytest.mark.asyncio
async def test_duplicate_notice_is_incomplete_and_empty_search_is_complete():
    source = AsyncMock()
    first = page([PET], next_page=1, total=3)
    second = page([PET, replace(PET, snr="S1000002")], 1, None, 3)
    source.search_page.side_effect = [first, second, page([])]
    result = await SearchService(source).search(SearchFilter())
    assert not result.complete and result.incomplete_reason == "duplicate_notice"
    assert (await SearchService(source).search(SearchFilter())).reports == ()
    with pytest.raises(TassoValidationError):
        await SearchService(source).search(SearchFilter(), max_pages=0)


def test_local_filters_and_unknown_coordinates():
    assert filter_report(PET, SearchFilter(), None) == PET
    assert filter_report(replace(PET, image_urls=()), SearchFilter(), None) is None
    assert filter_report(replace(PET, loss_location=None), SearchFilter(), None) is None
    assert filter_report(PET, SearchFilter(color="black"), None) is None
    assert filter_report(PET, SearchFilter(), date(2027, 1, 1)) is None
    assert filter_report(replace(PET, loss_date=None), SearchFilter(), TODAY) is None
    filters = SearchFilter(latitude=50.1, longitude=8.7)
    assert filter_report(PET, filters, None) == PET
    assert filter_report(PET, replace(filters, include_without_coordinates=False), None) is None
    located = replace(PET, latitude=50.1, longitude=8.7)
    assert filter_report(located, filters, None).distance_km == 0
    assert filter_report(replace(located, latitude=40), filters, None) is None
    assert 100 < distance_km(0, 0, 1, 0) < 112


@pytest.mark.parametrize(
    "kwargs",
    [
        {"latitude": 1},
        {"latitude": 91, "longitude": 0},
        {"latitude": float("nan"), "longitude": 0},
        {"radius_km": 1},
        {"country": 2},
        {"sex": "unknown"},
        {"species": "unknown"},
        {"sort": "unknown"},
        {"max_age_days": 0},
        {"transponder": "abc"},
    ],
)
def test_invalid_filters(kwargs):
    with pytest.raises(TassoValidationError):
        SearchFilter(**kwargs)


def test_public_serialization():
    assert PET.to_dict()["loss_date"] == "2026-11-28"
    assert replace(PET, loss_date=None, image_urls=()).to_dict()["primary_image_url"] is None
    assert SearchFilter(species=Species.DOG).species.value == "1"
