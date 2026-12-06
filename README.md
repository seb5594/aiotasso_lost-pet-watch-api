# Lost Pet Watch API

An asynchronous Python client for public missing-pet notices from TASSO e.V., maintained as part of **Lost Pet Watch**.
This independent community project is not affiliated with TASSO. It does not access private
owner records, register animals or submit sighting forms.

> [!WARNING]
> **A personal message to anyone who believes black cats bring bad luck:**
>
> I created this project to help missing animals find their way home. Black cats deserve just as much love and protection as any other animal.
>
> If you even think about abusing this tool for fun, out of boredom, or because of superstition to hunt black cats or hurt them: Keep your damn hands off it! And may Satan haunt you in your sleep when you least expect it and make your life hell on earth!!!
>
> **Help these animals. They are scared enough already.**

```python
import asyncio
from lost_pet_watch_api import TassoClient, SearchFilter


async def main():
    async with TassoClient() as client:
        snapshot = await client.search_missing_pets(
            SearchFilter(
                latitude=50.1061,
                longitude=8.7487,
                radius_km=10,
                max_age_days=90,
            )
        )
        if not snapshot.complete:
            raise RuntimeError(snapshot.incomplete_reason)
        for report in snapshot.reports:
            print(report.name, report.detail_url)


asyncio.run(main())
```

Install with `pip install lost-pet-watch-api` (Python 3.9 or newer). The former
`aiotasso_tierregister` import remains as a compatibility alias.
For development: `pip install -e '.[dev]'`, `ruff check .`, `mypy`, and
`pytest --cov --cov-report=term-missing`.

## Contract

`search_page()` retrieves one page; `search_missing_pets()` returns a `SearchSnapshot` with
explicit completeness, server total and filtered reports. The server total includes older
notices and is not the filtered result count. `get_report(snr)` retrieves the full public
profile and caches it for 24 hours. Inject an `aiohttp.ClientSession` to share a session;
the client never closes a caller-owned session. Cancelled requests remain cancellable.

Searches default to real photos and a usable location. Coordinates are optional, and a
missing coordinate is never geocoded or fabricated. Loss dates are calendar dates, not UTC
timestamps. `today=` allows callers to select the date in their local timezone.

Pagination has a default budget of 100 pages. A budget limit, changed result set, repeated
page or inconsistent order produces an incomplete snapshot. Do not remove existing items
or replace a complete cache with it. Offset pagination cannot provide transactional
consistency; the first page is checked again after a multi-page scan to detect changes.

Requests are separated by at least two seconds. HTTP 429 raises `TassoRateLimitError` and
preserves the server cooldown. Transient server/network failures get two bounded retries.
No browser, login, API key or JavaScript execution is needed.

## Website adapter and maintenance

The source is HTML, not an officially supported JSON search API. See
[the observed protocol](docs/protocol.md) and [architecture](docs/architecture.md).
TASSO's robots.txt excludes the search path for general crawlers. The project owner explicitly
chose this read-only HTML adapter despite that directive; this is not a claim of permission
from TASSO. Keep polling conservative (the companion integration defaults to six hours).
Access failures are surfaced, not worked around with browser impersonation or CAPTCHA solving.

`validate_identifier()` checks format only, never whether an identifier is registered.
`create_sighting_draft()` prepares local data and an official link; it submits nothing.

[Deutsch](README.de.md) · [MIT license](LICENSE)
