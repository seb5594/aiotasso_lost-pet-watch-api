"""Bounded, cancellable HTTP requests with shared throttling."""

from __future__ import annotations

import asyncio
import math
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional
from urllib.parse import urljoin, urlsplit

import aiohttp

from ..domain.errors import (
    TassoConnectionError,
    TassoRateLimitError,
    TassoTimeoutError,
    TassoValidationError,
)
from .urls import safe_url


def retry_delay(value: Optional[str]) -> float:
    """Accept both Retry-After formats without a tight retry loop."""
    if value:
        try:
            delay = float(value)
            return max(0, delay) if math.isfinite(delay) else 60
        except ValueError:
            try:
                moment = parsedate_to_datetime(value)
                return max(0, (moment - datetime.now(timezone.utc)).total_seconds())
            except (ValueError, TypeError, OverflowError):
                pass
    return 60


class HttpTransport:
    def __init__(
        self,
        session: Optional[aiohttp.ClientSession] = None,
        *,
        timeout: float = 20,
        min_interval: float = 2,
    ) -> None:
        if timeout <= 0 or min_interval < 0:
            raise TassoValidationError("Invalid timeout or request interval")
        self._session = session
        self._owns_session = session is None
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._min_interval = min_interval
        self._lock = asyncio.Lock()
        self._next_request = 0.0

    async def close(self) -> None:
        if self._owns_session and self._session is not None:
            await self._session.close()
            self._session = None

    async def get(self, url: str) -> tuple[str, str]:
        """Return text and final URL, never following a redirect to another host."""
        target = safe_url(url)
        if urlsplit(target).hostname not in ("www.tasso.net", "tasso.net"):
            raise TassoValidationError("Only the public TASSO website can be queried")
        if self._session is None:
            self._session = aiohttp.ClientSession()
        if self._session.closed:
            raise TassoConnectionError("The supplied HTTP session is closed")
        async with self._lock:
            for attempt in range(3):
                await asyncio.sleep(max(0, self._next_request - time.monotonic()))
                self._next_request = time.monotonic() + self._min_interval
                try:
                    return await self._request(target)
                except TassoRateLimitError as error:
                    self._next_request = max(
                        self._next_request, time.monotonic() + error.retry_after
                    )
                    # Let the caller schedule a long cooldown rather than blocking HA setup.
                    raise
                except (aiohttp.ClientError, asyncio.TimeoutError, _TransientError) as error:
                    if attempt == 2:
                        if isinstance(error, asyncio.TimeoutError):
                            raise TassoTimeoutError("TASSO request timed out") from error
                        raise TassoConnectionError("TASSO request failed") from error
                    self._next_request = max(self._next_request, time.monotonic() + 2**attempt)
        raise AssertionError("unreachable")  # pragma: no cover

    async def _request(self, url: str) -> tuple[str, str]:
        assert self._session is not None
        for _ in range(5):
            async with self._session.get(
                url,
                timeout=self._timeout,
                allow_redirects=False,
                headers={
                    "User-Agent": "aiotasso-tierregister/0.1.0 "
                    "(+https://github.com/seb5594/aiotasso_tierregister)",
                    "Accept": "text/html",
                    "Accept-Language": "de-DE,de;q=0.9",
                },
            ) as response:
                if response.status in (301, 302, 303, 307, 308):
                    location = response.headers.get("Location")
                    if not location:
                        raise TassoConnectionError("Redirect has no destination")
                    url = safe_url(urljoin(url, location))
                    if urlsplit(url).hostname not in ("www.tasso.net", "tasso.net"):
                        raise TassoConnectionError("Unexpected redirect host")
                    continue
                if response.status == 429:
                    raise TassoRateLimitError(retry_delay(response.headers.get("Retry-After")))
                if response.status >= 500:
                    raise _TransientError()
                if response.status != 200:
                    raise TassoConnectionError(f"TASSO returned HTTP {response.status}")
                if response.content_type not in ("text/html", "application/xhtml+xml"):
                    raise TassoConnectionError("Unexpected response content type")
                data = bytearray()
                async for chunk in response.content.iter_chunked(65536):
                    data.extend(chunk)
                    if len(data) > 4 * 1024 * 1024:
                        raise TassoConnectionError("TASSO response exceeds the size limit")
                try:
                    return data.decode(response.charset or "utf-8"), str(response.url)
                except (UnicodeError, LookupError) as error:
                    raise TassoConnectionError("Invalid response encoding") from error
        raise TassoConnectionError("Too many redirects")


class _TransientError(Exception):
    """Internal marker for retryable server failures."""
