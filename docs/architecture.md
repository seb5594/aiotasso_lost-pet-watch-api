# Four layers

| Layer | Package | Responsibility |
| --- | --- | --- |
| Domain | `domain` | Immutable report/query values, errors, source protocol |
| Application | `application` | Complete searches, local filtering, distance, local reporting helpers |
| Infrastructure | `infrastructure` | aiohttp, throttling, URL validation, HTML adapter, detail cache |
| Presentation | `api.py`, public exports | Stable async facade and dependency composition |

Dependencies point toward domain contracts. The application accepts a `ReportSource`;
it imports neither HTTP libraries nor Home Assistant. `TassoClient` composes the concrete
website source. Home Assistant consumes only the public library API.

English comments explain protocol assumptions and failure handling. Fixtures and fake
sources test the same contracts independently from the transport. Transport tests mock
HTTP responses, including content limits, redirects, cancellation-compatible retries,
rate limiting and ownership of injected sessions.
