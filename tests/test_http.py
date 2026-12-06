"""Exercise transport failures, ownership and the public facade without networking."""

import asyncio
import inspect
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import aiohttp
import aioresponses.core as response_core
import pytest
from aioresponses import aioresponses

from lost_pet_watch_api import SearchFilter, TassoClient, detail_url, search_url
from lost_pet_watch_api.domain.errors import (
    TassoConnectionError,
    TassoRateLimitError,
    TassoTimeoutError,
    TassoValidationError,
)
from lost_pet_watch_api.infrastructure.http import HttpTransport, retry_delay
from lost_pet_watch_api.infrastructure.source import WebsiteSource

URL = "https://www.tasso.net/test"
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def no_delays(monkeypatch):
    # aioresponses predates aiohttp 3.14's new constructor-only parameter.
    if "stream_writer" in inspect.signature(aiohttp.ClientResponse).parameters:

        class CompatibleResponse(aiohttp.ClientResponse):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, stream_writer=Mock(output_size=0), **kwargs)

        monkeypatch.setattr(response_core, "ClientResponse", CompatibleResponse)
    monkeypatch.setattr(
        response_core,
        "stream_reader_factory",
        lambda loop: aiohttp.StreamReader(Mock(_reading_paused=False), limit=2**16, loop=loop),
    )
    with patch("lost_pet_watch_api.infrastructure.http.asyncio.sleep", new=AsyncMock()):
        yield


async def test_facade_and_session_ownership():
    filters = SearchFilter(require_image=False, require_location=False)
    with aioresponses() as mock:
        mock.get(
            search_url(filters),
            body=(FIXTURES / "empty.html").read_text(),
            content_type="text/html",
            repeat=True,
        )
        mock.get(
            detail_url("S1000001"),
            body=(FIXTURES / "detail.html").read_text(),
            content_type="text/html",
        )
        async with TassoClient(min_interval=0) as client:
            assert not (await client.search_page(filters)).reports
            assert (await client.search_missing_pets(filters)).complete
            first = await client.get_report("S1000001")
            assert await client.get_report("S1000001") is first
        assert client._transport._session is None
    async with aiohttp.ClientSession() as session:
        client = TassoClient(session)
        await client.close()
        assert not session.closed
    with pytest.raises(TassoConnectionError):
        await client._transport.get(URL)


async def test_custom_user_agent_identifies_the_rebranded_library():
    with aioresponses() as mock:
        mock.get(URL, body="ok", content_type="text/html")
        async with TassoClient(min_interval=0) as client:
            assert await client._transport.get(URL) == ("ok", URL)
        call = next(calls[0] for (method, _url), calls in mock.requests.items() if method == "GET")
        assert call.kwargs["headers"]["User-Agent"] == (
            "Lost Pet Watch API (aiotasso_lost-pet-watch-api)"
        )


@pytest.mark.parametrize("status", [403, 404, 410])
async def test_http_errors(status):
    with aioresponses() as mock:
        mock.get(URL, status=status)
        async with TassoClient(min_interval=0) as client:
            with pytest.raises(TassoConnectionError):
                await client._transport.get(URL)


@pytest.mark.parametrize(
    "error,expected",
    [
        (aiohttp.ClientConnectionError(), TassoConnectionError),
        (asyncio.TimeoutError(), TassoTimeoutError),
    ],
)
async def test_exhausted_retries(error, expected):
    with aioresponses() as mock:
        mock.get(URL, exception=error, repeat=True)
        async with TassoClient(min_interval=0) as client:
            with pytest.raises(expected):
                await client._transport.get(URL)


async def test_retry_then_success_and_cooldown():
    with aioresponses() as mock:
        mock.get(URL, status=503)
        mock.get(URL, body="ok", content_type="text/html")
        mock.get(URL, status=429, headers={"Retry-After": "120"})
        async with TassoClient(min_interval=0) as client:
            assert (await client._transport.get(URL))[0] == "ok"
            with pytest.raises(TassoRateLimitError) as error:
                await client._transport.get(URL)
            assert error.value.retry_after == 120


@pytest.mark.parametrize(
    "kwargs",
    [
        {"content_type": "application/json", "body": "{}"},
        {"content_type": "text/html", "body": b"\xff"},
        {"content_type": "text/html; charset=unknown", "body": b"x"},
        {"content_type": "text/html", "body": "x" * (4 * 1024 * 1024 + 1)},
        {"status": 302},
        {"status": 302, "headers": {"Location": "https://ted.tasso.net/test"}},
    ],
)
async def test_reject_invalid_responses(kwargs):
    with aioresponses() as mock:
        mock.get(URL, **kwargs)
        async with TassoClient(min_interval=0) as client:
            with pytest.raises(TassoConnectionError):
                await client._transport.get(URL)


async def test_redirects():
    with aioresponses() as mock:
        mock.get(URL, status=302, headers={"Location": "/next"})
        mock.get("https://www.tasso.net/next", body="ok", content_type="text/html")
        async with TassoClient(min_interval=0) as client:
            assert await client._transport.get(URL) == ("ok", "https://www.tasso.net/next")
    with aioresponses() as mock:
        mock.get(URL, status=302, headers={"Location": URL}, repeat=True)
        async with TassoClient(min_interval=0) as client:
            with pytest.raises(TassoConnectionError, match="Too many"):
                await client._transport.get(URL)
    with pytest.raises(TassoValidationError):
        await HttpTransport().get("https://ted.tasso.net/test")


async def test_cache_eviction():
    transport = AsyncMock()
    transport.get.return_value = ((FIXTURES / "detail.html").read_text(), detail_url("S1000001"))
    source = WebsiteSource(transport)
    source._cache = {str(i): (float("inf"), None) for i in range(1000)}
    assert (await source.get_report("S1000001")).snr == "S1000001"
    assert len(source._cache) == 1000 and "0" not in source._cache


def test_validation_and_retry_after():
    for kwargs in [{"timeout": 0}, {"min_interval": -1}]:
        with pytest.raises(TassoValidationError):
            HttpTransport(**kwargs)
    assert retry_delay(None) == retry_delay("bad") == 60
    assert retry_delay("-2") == 0
    future = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=100))
    assert 98 <= retry_delay(future) <= 100


async def test_cancellation_is_not_retried():
    with aioresponses() as mock:
        mock.get(URL, exception=asyncio.CancelledError())
        async with TassoClient(min_interval=0) as client:
            with pytest.raises(asyncio.CancelledError):
                await client._transport.get(URL)
        assert sum(len(calls) for calls in mock.requests.values()) == 1
