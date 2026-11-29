# aiotasso-tierregister

Asynchrone Python-Bibliothek für die öffentlichen TASSO-Suchmeldungen vermisster Tiere.
Unabhängiges Community-Projekt ohne Verbindung zu TASSO e.V.; kein Zugriff auf private
Halterdaten, keine Registrierung und kein automatisches Absenden von Sichtungen.

Installation nach Veröffentlichung: `pip install aiotasso-tierregister` (Python ≥ 3.9).
Beispiel und vollständige API-Hinweise: [English README](README.md).

`TassoClient.search_missing_pets(SearchFilter(...))` liefert Treffer und ausdrücklich
`complete`. Nur vollständige Ergebnisse dürfen einen bestehenden Datenbestand ersetzen.
Die Filter unterstützen Tierart, Umkreis, Alter der Verlustmeldung, Farbe, Kennzeichnung
und Fotos. Ohne echte Koordinaten bleibt die Entfernung unbekannt; es wird kein Marker
erfunden. Die Home-Assistant-Integration verwendet standardmäßig 20 km, 90 Tage und
sechs Stunden zwischen Suchläufen. Eine eigene aiohttp-Session kann übergeben werden.

Die Bibliothek liest HTML, keine offiziell veröffentlichte API. Änderungen der Webseite
lösen erkennbare Fehler aus. TASSO schließt die Suchpfade in robots.txt aus; der
Projektinhaber hat den HTML-Zugriff dennoch ausdrücklich gewünscht. Das bedeutet keine
Freigabe durch TASSO. Bitte sparsam abrufen.

[Protokollanalyse](docs/protocol.md) · [Vier Schichten](docs/architecture.md) · [MIT](LICENSE)
