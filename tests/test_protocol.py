"""Observed fixtures plus targeted corruptions of their protocol boundaries."""

import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from aiotasso_tierregister import (
    SearchFilter,
    Species,
    create_sighting_draft,
    detail_url,
    search_url,
    validate_identifier,
    validate_snr,
)
from aiotasso_tierregister.domain.errors import (
    TassoNotFoundError,
    TassoParseError,
    TassoValidationError,
)
from aiotasso_tierregister.infrastructure.parser import HtmlParser, _date, _image
from aiotasso_tierregister.infrastructure.urls import safe_url

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name):
    return (FIXTURES / f"{name}.html").read_text()


def test_live_search_and_detail_shapes():
    parser = HtmlParser()
    page = parser.search_page(fixture("search"), search_url(SearchFilter()), 0)
    assert len(page.reports) == 10 and page.next_page == 1
    assert page.reports[0].snr == "S1000001"
    assert page.reports[0].name == "PET_1"
    assert any(report.has_coordinates for report in page.reports)
    assert any(report.primary_image_url for report in page.reports)
    report = parser.report(fixture("detail"), detail_url("S1000001"), "S1000001")
    assert report.snr == "S1000001" and report.name == "PET_1"
    assert report.species and report.loss_location and report.loss_date
    assert parser.search_page(fixture("empty"), search_url(SearchFilter()), 0).total_count == 0
    with pytest.raises(TassoNotFoundError):
        parser.report(fixture("empty"), detail_url("S1000001"), "S1000001")


@pytest.mark.parametrize(
    "html,url",
    [
        ("<html>Something changed</html>", "https://www.tasso.net/"),
        ("Error", "https://www.tasso.net/Fehler"),
        ("Fehler bei der Suche nach Suchmeldungen", "https://www.tasso.net/"),
    ],
)
def test_not_a_silent_empty_result(html, url):
    with pytest.raises(TassoParseError):
        HtmlParser().search_page(html, url, 0)


@pytest.mark.parametrize(
    "old,new",
    [
        ("Suchmeldungen gefunden", "Count changed"),
        ("suchmeldung-list-column", "unknown-column"),
        ("lnkSuchmeldungDetail", "unknown-link"),
        ("snr=S1000001", "snr=invalid"),
        ("pi=1", "pi=bad"),
    ],
)
def test_changed_search_schema(old, new):
    with pytest.raises(TassoParseError):
        HtmlParser().search_page(fixture("search").replace(old, new), search_url(SearchFilter()), 0)


def test_bad_marker_and_missing_pagination():
    with pytest.raises(TassoParseError):
        HtmlParser().search_page(
            fixture("search") + "<script>setzeMarker({broken});</script>",
            search_url(SearchFilter()),
            0,
        )
    text = re.sub(r'<a[^>]+id="lnkNaechsteSeite".*?</a>', "", fixture("search"), flags=re.S)
    with pytest.raises(TassoParseError):
        HtmlParser().search_page(text, search_url(SearchFilter()), 0)
    with pytest.raises(TassoParseError):
        HtmlParser().report(fixture("detail"), detail_url("S1000002"), "S1000002")
    with pytest.raises(TassoParseError):
        HtmlParser().report("<p>Unknown</p>", detail_url("S1000001"), "S1000001")


def test_url_encoding_and_filter_protocol():
    filters = SearchFilter(
        latitude=50.1061,
        longitude=8.7487,
        species=Species.DOG,
        postal_code_or_city="63067 Offenbach",
        breed="Mixed",
        sex="3",
        with_chip=True,
        with_tattoo=True,
        without_identification=True,
        only_without_coordinates=True,
        transponder="123456789012345",
    )
    params = parse_qs(urlsplit(search_url(filters, 2)).query)
    assert params["bt"] == ["50,1061"] and params["lt"] == ["8,7487"]
    assert params["pi"] == ["2"] and params["ta"] == ["1"] and params["ent"] == ["20"]
    for key in ["mb", "mc", "mt", "ok", "oko"]:
        assert params[key] == ["1"]
    assert safe_url("http://www.tasso.net/test") == "https://www.tasso.net/test"
    for value in [
        "https://evil.test/x",
        "javascript:alert(1)",
        "https://a@www.tasso.net/x",
        "https://www.tasso.net:1234/x",
    ]:
        with pytest.raises(TassoValidationError):
            safe_url(value)
    with pytest.raises(TassoValidationError):
        search_url(filters, -1)
    assert validate_snr(" s1000001 ") == "S1000001"
    with pytest.raises(TassoValidationError):
        validate_snr("no")


def test_dates_images_and_local_reporting():
    assert _date("unknown") is None
    with pytest.raises(TassoParseError):
        _date("32.13.2026")
    assert _image("/Platzhalter.jpg") is None and _image("") is None
    assert _image("https://evil.test/a.jpg") is None
    assert validate_identifier("tkn", "40001")["syntax_valid"]
    assert not validate_identifier("tkn", "40000")["syntax_valid"]
    assert not validate_identifier("transponder", "bad")["syntax_valid"]
    assert validate_identifier("transponder", "1234567890")["syntax_valid"]
    with pytest.raises(TassoValidationError):
        validate_identifier("unknown", "123")
    draft = create_sighting_draft("S1000001", "Example location", notes="Seen walking")
    assert not draft["submitted"] and "snr=S1000001" in draft["action_url"]
    for kwargs in [
        {"location_note": ""},
        {"location_note": "x", "latitude": 1},
        {"location_note": "x", "latitude": 100, "longitude": 0},
    ]:
        with pytest.raises(TassoValidationError):
            create_sighting_draft("S1000001", **kwargs)


def test_truncated_cards_and_broken_embedded_images():
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(fixture("search"), "html.parser")
    soup.select_one(".suchmeldung-list > article").decompose()
    with pytest.raises(TassoParseError, match="Pagination"):
        HtmlParser().search_page(str(soup), search_url(SearchFilter()), 0)
    broken = fixture("search") + r"""<script>$("#Image-99").attr('src', '\u');</script>"""
    with pytest.raises(TassoParseError, match="image"):
        HtmlParser().search_page(broken, search_url(SearchFilter()), 0)


def test_official_assistance_links():
    from aiotasso_tierregister import get_reporting_links

    links = get_reporting_links()
    assert "notice" not in links and links["hotline"] == "tel:+496190937300"
    assert all(
        url.startswith("https://www.tasso.net/") for key, url in links.items() if key != "hotline"
    )
    assert "snr=S1000001" in get_reporting_links("S1000001")["notice"]
