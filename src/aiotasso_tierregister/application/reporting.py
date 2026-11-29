"""Local assistance; no sightings or private-register lookups are submitted."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from ..domain.errors import TassoValidationError
from ..domain.models import valid_coordinates

LOOKUP_BASE = "https://www.tasso.net/Tierregister/Tier-gefunden/"


def validate_identifier(identifier_type: str, value: str) -> dict[str, Any]:
    """Check format only, not existence, ownership or a server-side checksum."""
    normalized = "".join(value.split())
    numeric = normalized.isascii() and normalized.isdigit()
    if identifier_type == "tkn":
        valid = numeric and len(normalized) <= 8 and int(normalized) > 40000
        url = LOOKUP_BASE + "TKN-Abfrage"
    elif identifier_type == "transponder":
        valid = numeric and len(normalized) in (10, 12, 15)
        url = LOOKUP_BASE + "Transponderabfrage"
    else:
        raise TassoValidationError("Unknown identifier type")
    return {
        "syntax_valid": valid,
        "identifier_type": identifier_type,
        "lookup_url": url,
        "register_verified": False,
    }


def sighting_draft(
    snr: str,
    location_note: str,
    *,
    notes: str = "",
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> dict[str, Any]:
    """Build a local draft for manual completion on the official website."""
    if not location_note.strip():
        raise TassoValidationError("A location description is required")
    if (latitude is None) != (longitude is None) or (
        latitude is not None
        and longitude is not None
        and not valid_coordinates(latitude, longitude)
    ):
        raise TassoValidationError("Invalid sighting coordinates")
    return {
        "snr": snr,
        "location_note": location_note.strip(),
        "notes": notes.strip(),
        "latitude": latitude,
        "longitude": longitude,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "submitted": False,
        "found_animal_guidance_url": "https://www.tasso.net/Tierregister/Tier-gefunden",
        "authority_reminder": "For a found animal, also notify the responsible local "
        "authority (Ordnungsamt; police outside office hours).",
    }


def reporting_links() -> dict[str, str]:
    """Official manual workflows, never automatic form submissions."""
    base = "https://www.tasso.net/Tierregister/"
    return {
        "found_animal": base + "Tier-gefunden",
        "missing_animal": base + "Tier-vermisst/Tier-vermisst-melden",
        "recovered_animal": base + "Daten-aendern/Tier-wieder-da",
        "tkn_lookup": LOOKUP_BASE + "TKN-Abfrage",
        "transponder_lookup": LOOKUP_BASE + "Transponderabfrage",
        "hotline": "tel:+496190937300",
    }
