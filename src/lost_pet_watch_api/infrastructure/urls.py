"""The observed website protocol, kept out of the public search model."""

from __future__ import annotations

import re
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit

from ..domain.errors import TassoValidationError
from ..domain.models import SearchFilter

BASE_URL = "https://www.tasso.net"
SEARCH_URL = BASE_URL + "/Tierregister/Suchmeldungen"


def validate_snr(snr: str) -> str:
    value = snr.strip().upper()
    if not re.fullmatch(r"S[0-9]{6,10}", value):
        raise TassoValidationError("Expected a TASSO search number such as S1234567")
    return value


def detail_url(snr: str) -> str:
    return SEARCH_URL + "?" + urlencode({"lang": "de-DE", "snr": validate_snr(snr)})


def safe_url(value: str, *, image: bool = False) -> str:
    """Accept only the observed TASSO hosts; normalize same-host HTTP links to HTTPS."""
    parsed = urlsplit(urljoin(SEARCH_URL, value))
    hosts = (
        {"www.tasso.net", "tasso.net"} if image else {"www.tasso.net", "tasso.net", "ted.tasso.net"}
    )
    if (
        parsed.scheme not in ("http", "https")
        or parsed.hostname not in hosts
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 80, 443)
    ):
        raise TassoValidationError("Unexpected external URL in TASSO response")
    return urlunsplit(("https", parsed.hostname or "www.tasso.net", parsed.path, parsed.query, ""))


def search_url(filters: SearchFilter, page_index: int = 0) -> str:
    if page_index < 0:
        raise TassoValidationError("Page index must be non-negative")
    params = {
        "lang": "de-DE",
        "li": str(filters.country),
        "sl": filters.sort.value,
        "pi": str(page_index),
    }
    for key, value in (
        ("ta", filters.species.value),
        ("ra", filters.breed),
        ("gl", filters.sex),
        ("tn", filters.transponder),
        ("po", filters.postal_code_or_city),
    ):
        if value:
            params[key] = value
    if filters.latitude is not None and filters.longitude is not None:
        params.update(
            bt=format(filters.latitude, ".8f").rstrip("0").rstrip(".").replace(".", ","),
            lt=format(filters.longitude, ".8f").rstrip("0").rstrip(".").replace(".", ","),
        )
    if filters.latitude is not None or filters.postal_code_or_city:
        params["ent"] = str(filters.radius_km)
    for key, enabled in (
        ("mb", filters.require_image),
        ("mc", filters.with_chip),
        ("mt", filters.with_tattoo),
        ("ok", filters.without_identification),
        ("oko", filters.only_without_coordinates),
    ):
        if enabled:
            params[key] = "1"
    return SEARCH_URL + "?" + urlencode(params, safe=",")
