"""Parse the observed HTML and JSON marker literals without executing scripts."""

from __future__ import annotations

import ast
import json
import re
from datetime import date, datetime
from typing import Optional
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup, Tag

from ..domain.errors import TassoNotFoundError, TassoParseError, TassoValidationError
from ..domain.models import MissingPetReport, SearchPage, valid_coordinates
from .urls import detail_url, safe_url, validate_snr

EMPTY_MESSAGE = "Zu Ihrer Anfrage konnte kein Ergebnis gefunden werden."
SNR = re.compile(r"\bS[0-9]{6,10}\b")
IMAGE_ASSIGNMENT = re.compile(
    r"\$\(\s*(['\"])(#[\w-]+)\1\s*\)\.attr\(\s*['\"]src['\"]\s*,\s*"
    r"(?P<literal>'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")\s*\)"
)


def _text(tag: Tag) -> str:
    return " ".join(tag.stripped_strings)


def _date(value: str) -> Optional[date]:
    match = re.search(r"\b\d{1,2}\.\d{1,2}\.\d{4}\b", value)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(), "%d.%m.%Y").date()
    except ValueError as error:
        raise TassoParseError("Invalid loss date in response") from error


def _image(value: str) -> Optional[str]:
    if "platzhalter" in value.casefold() or not value.strip():
        return None
    try:
        return safe_url(value, image=True)
    except (ValueError, TassoValidationError):
        return None


def _document(html: str, source_url: str) -> BeautifulSoup:
    soup = BeautifulSoup(html, "html.parser")
    if "/Fehler" in source_url or "Fehler bei der Suche nach Suchmeldungen" in soup.get_text():
        raise TassoParseError("TASSO returned a search error page")
    return soup


def _markers(soup: BeautifulSoup) -> dict[str, tuple[float, float]]:
    result: dict[str, tuple[float, float]] = {}
    decoder = json.JSONDecoder()
    for script in soup.find_all("script"):
        text = str(script.string or "")
        for match in re.finditer(r"\bsetzeMarker\s*\(\s*", text):
            try:
                value, _ = decoder.raw_decode(text[match.end() :])
                if value.get("Zentrum"):
                    continue
                modal = BeautifulSoup(value.get("ModalInhalt") or "", "html.parser")
                link = modal.select_one("a[href*='snr=']")
                if link is None:
                    raise ValueError("Marker has no notice reference")
                snr = parse_qs(urlsplit(str(link["href"])).query)["snr"][0]
                latitude, longitude = float(value["Latitude"]), float(value["Longitude"])
                if not valid_coordinates(latitude, longitude):
                    raise ValueError("Invalid marker coordinates")
                result[validate_snr(snr)] = latitude, longitude
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise TassoParseError("Invalid embedded map data") from error
    return result


def _assigned_images(soup: BeautifulSoup) -> dict[str, str]:
    result: dict[str, str] = {}
    for script in soup.find_all("script"):
        for match in IMAGE_ASSIGNMENT.finditer(str(script.string or "")):
            # literal_eval accepts string literals, never arbitrary JavaScript expressions.
            try:
                value = ast.literal_eval(match.group("literal"))
            except (ValueError, SyntaxError) as error:
                raise TassoParseError("Invalid embedded image data") from error
            if isinstance(value, str) and (url := _image(value)):
                result[match.group(2)[1:]] = url
    return result


class HtmlParser:
    """An empty result is accepted only with the website's explicit empty marker."""

    def search_page(self, html: str, source_url: str, page_index: int) -> SearchPage:
        soup = _document(html, source_url)
        cards = soup.select(".suchmeldung-list > article")
        if not cards:
            if EMPTY_MESSAGE in soup.get_text():
                return SearchPage((), page_index, None, 0, source_url)
            raise TassoParseError("Search result structure is missing")
        total_match = re.search(r"([\d.]+)\s+Suchmeldungen gefunden", soup.get_text(" "))
        if total_match is None:
            raise TassoParseError("Search result count is missing")
        try:
            total = int(total_match.group(1).replace(".", ""))
        except ValueError as error:
            raise TassoParseError("Invalid result count") from error
        markers, assigned = _markers(soup), _assigned_images(soup)
        reports: list[MissingPetReport] = []
        for card in cards:
            link = card.select_one("a[id$='lnkSuchmeldungDetail']")
            columns = card.select(".suchmeldung-list-column")
            if link is None or len(columns) < 6:
                raise TassoParseError("Incomplete notice card")
            try:
                snr = validate_snr(parse_qs(urlsplit(str(link["href"])).query)["snr"][0])
            except (KeyError, ValueError) as error:
                raise TassoParseError("Notice card has no valid search number") from error
            images: list[str] = []
            for image in card.select("img.suchmeldung-vorschau"):
                url = assigned.get(str(image.get("id", ""))) or _image(str(image.get("src", "")))
                if url and url not in images:
                    images.append(url)
            latitude, longitude = markers.get(snr, (None, None))
            sex = (
                "männlich"
                if card.select_one(".fa-mars")
                else ("weiblich" if card.select_one(".fa-venus") else None)
            )
            reports.append(
                MissingPetReport(
                    snr=snr,
                    name=_text(link).split(" - Suche in ", 1)[0],
                    species=_text(columns[0]),
                    detail_url=detail_url(snr),
                    breed=_text(columns[1]) or None,
                    color=_text(columns[2]) or None,
                    sex=sex,
                    loss_date=_date(_text(columns[4])),
                    loss_location=_text(columns[5]) or None,
                    latitude=latitude,
                    longitude=longitude,
                    image_urls=tuple(images),
                )
            )
        next_link = soup.select_one("a[id='lnkNaechsteSeite'][href]")
        next_page = None
        if next_link is not None:
            try:
                href = safe_url(str(next_link["href"]))
                next_page = int(parse_qs(urlsplit(href).query)["pi"][0])
            except (KeyError, ValueError) as error:
                raise TassoParseError("Invalid pagination link") from error
        expected = min(10, max(0, total - page_index * 10))
        if len(reports) != expected or (next_page is None and total > (page_index + 1) * 10):
            raise TassoParseError("Pagination and result count disagree")
        return SearchPage(tuple(reports), page_index, next_page, total, source_url)

    def report(self, html: str, source_url: str, snr: str) -> MissingPetReport:
        soup = _document(html, source_url)
        if EMPTY_MESSAGE in soup.get_text():
            raise TassoNotFoundError("The public notice is no longer available")
        table = soup.select_one(".daten-tabelle-grau")
        if table is None:
            raise TassoParseError("Notice detail structure is missing")
        fields: dict[str, str] = {}
        for label in table.find_all("strong"):
            parent = label.parent
            value = parent.find_next_sibling("div") if parent is not None else None
            if value is not None:
                fields[_text(label)] = _text(value)
        if fields.get("Suchdienstnummer") != validate_snr(snr):
            raise TassoParseError("Response contains a different notice")
        heading = soup.select_one("article h1") or soup.select_one("h1")
        if heading is None or not fields.get("Tierart"):
            raise TassoParseError("Required profile fields are missing")
        images = tuple(
            dict.fromkeys(
                image
                for link in soup.select("a[href*='/VollbildInternetseite/']")
                if (image := _image(str(link["href"])))
            )
        )
        notes = soup.select_one("[id$='_pSearchOptionsList']")
        poster = soup.select_one("a[id$='_lnkBtnPdf']")
        return MissingPetReport(
            snr=snr,
            name=_text(heading),
            species=fields["Tierart"],
            detail_url=detail_url(snr),
            breed=fields.get("Rasse"),
            sex=fields.get("Geschlecht, Kastriert / Sterilisiert"),
            color=fields.get("Farbe"),
            birth_date_text=fields.get("Geburtsjahr / -datum"),
            special_features=fields.get("Besondere Kennzeichen"),
            description=_text(notes) if notes else None,
            loss_date=_date(fields.get("Verlustdatum", "")),
            loss_location=fields.get("Verlustort"),
            image_urls=images,
            marking_hint=fields.get("Transpondernr."),
            poster_url=safe_url(str(poster["href"])) if poster else None,
        )
