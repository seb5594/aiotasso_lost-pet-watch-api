# Observed public website protocol

Observed on 2026-11-28 at <https://www.tasso.net/Tierregister/Suchmeldungen>.
This is a reverse-engineered HTML interface, not a published API contract. No private
register, owner address or authentication endpoint is queried.

## Requests

The ASP.NET search form translates selections into GET query parameters. Results are
rendered in the response HTML, ten notices per page. JavaScript replaces preview images
and creates map markers; it is parsed as narrowly defined data, never executed.
`User-Agent: Lost Pet Watch API (aiotasso_lost-pet-watch-api)`, `Accept: text/html` and German
language are sent.
Some generic clients received HTTP 410 during investigation; this remains a visible
connection error, never an empty search. `lang=de-DE` stabilizes field labels.

| Parameter | Observed meaning |
| --- | --- |
| `ta` | empty: all; `1`: dog; `2`: cat; `SONSTIGE`: other |
| `li` | `1`: Germany; `-1`: abroad |
| `po` | Postcode or city text |
| `bt`, `lt` | Latitude, longitude, using decimal commas |
| `ent` | Radius in km; supported client range 5–100, steps of 5 |
| `sl` | `4`: creation order; `12`: descending loss date; `18`: distance |
| `ra`, `gl` | Breed; sex (`2`: male, `3`: female) |
| `mb`, `mc`, `mt`, `ok`, `oko` | Photo, transponder, tattoo, no identification, non-mappable location; enabled with `1` |
| `tn` | Transponder search filter |
| `snr` | Stable search notice number, e.g. `S1000001` |
| `pi`, `lp` | Zero-based result page and local position (0–9) |

No server-side color or loss-age filter was observed. These are applied locally.
The site's zero-radius behavior was not established, so zero is rejected.
A regionally returned notice without coordinates can be included, but its distance is
unknown. The client cannot independently prove that such a notice lies within the radius.
Coordinates, when supplied, are checked against the requested radius using haversine distance.

## Parsing boundaries

Cards are `article` children of `.suchmeldung-list`. Their six
`.suchmeldung-list-column` fields contain species, breed, color, a loss-information
heading, loss date plus SNR, and loss location. The detail anchor ends in
`lnkSuchmeldungDetail`. Sex icons use `fa-mars` and `fa-venus`.

Real preview URLs are assignments of the form `$("#Image-N").attr('src', '...')`.
The initial image often shows a placeholder, even when the notice has a real photo.
Placeholder URLs never satisfy the photo requirement. Only validated TASSO HTTPS image
URLs are exposed. `setzeMarker({...})` JSON supplies coordinates; the marker's notice
anchor supplies the stable SNR. Center markers (`Zentrum`) and transient numeric marker
IDs do not identify animals. Missing coordinates are never guessed from location text.

The total appears as `N Suchmeldungen gefunden`. The next-page anchor is
`lnkNaechsteSeite`; it occurs twice on normal pages. Explicit no-results text is
`Zu Ihrer Anfrage konnte kein Ergebnis gefunden werden.` Unknown layouts, error pages
(including HTTP 200 `/Fehler`), missing pagination and malformed markers raise errors.

Details use `.daten-tabelle-grau` labels: `Suchdienstnummer`, `Tierart`, `Rasse`,
`Geschlecht, Kastriert / Sterilisiert`, `Farbe`, `Geburtsjahr / -datum`,
`Besondere Kennzeichen`, `Transpondernr.`, `Verlustdatum`, `Verlustort`.
Free text is in the element ending `_pSearchOptionsList`. Full images link through
`/VollbildInternetseite/`. The poster link points to the separate `ted.tasso.net`
PDF service; it is exposed as a link, not fetched. Transponder hints remain masked.
A removed detail may redirect to `?nr=1` and the explicit no-results page.

## Completeness and load

For an age limit, searches request loss-date order and stop after a fully dated page
older than the cutoff. Dates exactly on the cutoff are included; undated reports cannot
satisfy a finite age filter. Unlimited mode includes undated reports.

The default budget is 100 pages. Duplicate notices, changing totals, repeated pages,
non-monotonic date order, invalid next-page progression and a changed first page after
multi-page traversal flag an incomplete snapshot. This detects many races but cannot
make an offset-based website transactional. The first page is reread after traversal.
A connection or parse failure raises; it never becomes an empty success.

Requests are serialized per client and spaced by two seconds, with 20-second timeouts,
a 4 MiB HTML limit, bounded redirects and two retries for transient failures.
429 cooldowns honor Retry-After. Detail caching lasts 24 hours, bounded to 1,000 notices.
Clients should be long-lived; separate clients do not share a global rate limiter.

## Identifier helpers and sightings

The observed TKN JavaScript accepts decimal digits, length at most eight, value above
40000. Transponder syntax accepts 10, 12 or 15 digits. Local checks do not establish
registration or ownership and do not replace server validation. The sighting form uses
ASP.NET postbacks; this project only prepares a draft and links to the official notice.
It neither submits a sighting nor handles CAPTCHA.

## Access policy and reproducibility

TASSO's robots.txt excludes the search and image paths. The project owner explicitly
requested this read-only adapter despite that exclusion. Public visibility is not an
endorsement or permission from TASSO; the integration is independent. No authentication
bypass or browser impersonation is implemented.

Fixtures preserve actual markup while replacing names, notice numbers, image identifiers,
locations and coordinates. Tests run offline; live website access is never a CI gate.
The shared Gemini analysis informed the investigation, but the wire format, pagination,
placeholder behavior and TKN validation above were verified against the website.
