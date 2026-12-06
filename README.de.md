# Lost Pet Watch API

Asynchrone Python-Bibliothek für öffentliche TASSO-Suchmeldungen vermisster Tiere als API-Komponente von **Lost Pet Watch**.
Unabhängiges Community-Projekt ohne Verbindung zu TASSO e.V.; kein Zugriff auf private
Halterdaten, keine Registrierung und kein automatisches Absenden von Sichtungen.

> [!WARNING]
> **Ein persönliches Wort an alle, die glauben, schwarze Katzen bringen Unglück:**
>
> Ich habe dieses Projekt ins Leben gerufen, um vermissten Tieren zu helfen und sie wieder nach Hause zu bringen. Schwarze Katzen verdienen genauso viel Liebe und Schutz wie jedes andere Tier.
>
> Falls du auf die Idee kommst, dieses Werkzeug aus Spaß, Langeweile oder Aberglauben zu missbrauchen, um schwarze Katzen zu jagen oder ihnen etwas anzutun: Lass verdammt noch mal die Finger davon! Und möge Satan dich dann völlig unerwartet im Schlaf heimsuchen und dir die Hölle auf Erden bereiten!!!
>
> **Helft diesen Tieren. Sie haben schon genug Angst.**

Installation: `pip install lost-pet-watch-api` (Python ≥ 3.9). Der frühere Import
`aiotasso_tierregister` bleibt als Kompatibilitäts-Alias verfügbar.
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
