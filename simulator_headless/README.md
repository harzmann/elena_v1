# ELENA Aufzugslabor – Raspberry Pi 1 B Headless 1.6.5

16 unabhängige Aufzugssimulationen mit je fünf Haltestellen, React-Webbedienung,
Telemetrie V2 über HTTPS an ELENA und lokalem persistentem SQLite-Ausfallpuffer.
Copyright © 2026 Jörg Harzmann. Es gelten die beiliegenden Nutzungsbedingungen.

Die Installation ist in **[INSTALLATION.md](INSTALLATION.md)** beschrieben.
Die Bedienung und sämtliche Personenparameter stehen in **[BENUTZERHANDBUCH.md](BENUTZERHANDBUCH.md)**.
**[TESTNACHWEIS.md](TESTNACHWEIS.md)** dokumentiert Softwaretests und die jeweils
durchgeführten Prüfungen am physischen Raspberry Pi 1 B.

## Betrieb

- Raspberry Pi OS Lite **32-bit**, Python ab 3.9, systemd, C++17-Compiler.
- Im Betrieb kein Node.js, npm, Docker, Monitor, Browser auf dem Pi oder PC erforderlich.
- React läuft im Browser des Bediengeräts. Die Simulation läuft ohne geöffneten Browser weiter.
- Aufruf im lokalen Netzwerk: `http://<IP-des-Pi>:8080`, Benutzer `admin`.
- Standard-Weblogin bei Erstinstallation: `admin` / `elena123`; ändern oder zurücksetzen im Menü **Login-Passwort**.
- Jeder Aufzug benötigt eine eigene ELENA-Geräte-ID und ein eigenes Gerätetoken.
- Standard: 16 × Personenbetrieb, Gemischt, Tagesverlauf, Normal, Autostart.
- Profileinstellungen sind nur bei gestoppter Simulation änderbar.
- Eigene Konfigurationsseite mit großen Formularfeldern, Aufzugsauswahl und Rückkehr
  zur Flotte; auf schmalen Displays stehen alle Felder untereinander.

## Architektur

`Browser (React) ↔ Python-Webdienst ↔ C++-Kern mit 16 Instanzen`

`C++-Zustände → direkt oder TCP/UDP/SocketCAN-Emulator → Protokolladapter → V2 → SQLite → HTTPS → ELENA`

Der vorhandene Pico-Kern wird unverändert eingebunden. Der native Adapter trennt die
Instanzen. Der Linux-Dienst ergänzt Konfiguration, Zeitprüfung, SQLite und Webzugriff.
Telemetrie V2 ergänzt Herkunft und Qualität jedes Datenpunkts. Der Server akzeptiert
weiterhin V1. Personenereignisse bleiben lokal. Reale Quellen nutzen dieselben
Adapter mit einer eigenen geprüften Zuordnung und ohne Simulationsersatzwerte.
Neue Installation: Aufzug 1 direkt, 2 Modbus/TCP, 3 BACnet/IP, 4 CANopen;
übrige Aufzüge direkt. Vorhandene Konfigurationen behalten ihren direkten Weg.

## Erfassungszeiten ab 1.6.4

Jede empfangene Antwort erhält einen einmaligen Software-Empfangszeitpunkt.
Felder derselben Modbus-Antwort, BACnet-RPM-Antwort oder CAN-PDO teilen diesen
Zeitpunkt; einzelne BACnet-/CAN-SDO-Antworten behalten getrennte Zeitpunkte.
Dies behauptet keine zeitgleiche physische Sensorerfassung innerhalb eines Geräts.
Direkte Modellwerte erhalten den Zeitpunkt ihres gemeinsamen Snapshots.

Zwischengespeicherte Messwerte behalten ihren ursprünglichen `observed_at`-Wert.
`age_ms` wird aus der monotonen Uhr bestimmt; Uhrkorrekturen schreiben keine
vorhandenen Erfassungszeiten um. Eine bei der Erfassung ungültige UTC-Uhr wird
später nicht nachträglich als gültiger Messzeitpunkt ausgegeben. Fehlende Werte,
Qualitätszustände, Nachlieferungen und unveränderliche Warteschlangeneinträge
bleiben erhalten. Das betrifft nur neu erzeugte Nachrichten, keine Altdaten.

1.6.5 erhält diese Semantik auch bei einem manuellen Stopp einer physischen
Erfassung: Die Stoppmeldung berechnet das Alter zum neuen Snapshot, ohne einen
älteren Alterswert aus der letzten Anzeige zu übernehmen.

## Entwicklung

Die vollständigen Quellen sind enthalten. Die native Bibliothek wird bei der Installation
auf dem Pi selbst gebaut, damit keine ARMv7-Bibliothek versehentlich auf ARMv6 verwendet wird.
Das Release enthält bereits fertige React-Webdateien.

Für Oberflächenänderungen auf einem Entwicklungsrechner: Node.js ab 22.12,
`npm ci` im Verzeichnis `frontend`, anschließend `npm run build` für einen lokalen
Entwicklungsbuild. Der Projekt-Releaseweg ist `python tools/build_headless.py` im
vollständigen ELENA-Quellbaum. Er prüft Herkunft, kanonische Eingaben, finale HTML-/JS-
Identitäten und sämtliche Dateien des fertigen ZIP-Pakets; private Belege bleiben extern.
Ein direktes `npm run build` erzeugt allein kein freigegebenes Installationspaket.

Im vollständigen Quellbaum für lokale Kerntests:

```sh
python3 simulator_headless/build_native.py --development
python3 -m unittest discover -s simulator_headless/tests -v
```

Der zusätzliche Abgleich mit dem echten ELENA-Pydantic-Schema benötigt die
Backend-Testumgebung. Die Produktion benötigt keine pip-Pakete.

## Sniffer und Service-WLAN ab 1.6.0

Der Menüpunkt **Sniffer** integriert den empfangenden Zweiport-Monitor für die
diDatatracker-Teststellung mit HEX/ASCII, Aufnahmen und CSV/TSV-Export.
**Service-AP** zeigt den USB-WLAN-Status. Einrichtung des RT3070-Access-Points,
Anschlüsse und Grenzen stehen in **[SNIFFER.md](SNIFFER.md)**.
