# Bereitstellungsstand â€“ 14. Dezember 2026

- Ã–ffentlicher Pilot: [https://elena.fleeton.info/](https://elena.fleeton.info/).
- Anwendungsstand: Pilot mit ELENA-Internettelefonie V0.11, SIP-Kontoprofil und Verwaltung von Servicerufnummern. Anmeldung erfolgt Ã¼ber ein Betreiberkonto mit OIDC/MFA.
- Die 20 Python-Anwendungsdateien wurden mit dem laufenden API-Image `elena-api:0.11.0` verglichen: keine Unterschiede. Datenbankrevision: `d93f0d220003`; Sicherung vor der Migration liegt im privaten Server-Releaseverzeichnis.
- Die öffentlich ausgelieferten JavaScript-/CSS-Bundles wurden mit dem geprüften lokalen Build verglichen: identisch (`elena-web:0.11.0`).
- API, Worker, Protokolldienst, Asterisk, Caddy, Keycloak, MQTT, PostgreSQL und TURN wurden laufend vorgefunden. Der einmalige Migrationsdienst gehÃ¶rt nicht zu den dauerhaft laufenden Diensten.
- Die Repository-Dokumentation und 3D-Ansichten werden getrennt Ã¼ber GitHub Pages verÃ¶ffentlicht. Der Ã¶ffentliche Pilot wird Ã¼ber Docker Compose betrieben.

Der Stand enthÃ¤lt keine praktischen Abnahmen fÃ¼r den vollstÃ¤ndigen Standortbetrieb. Reale GerÃ¤te-/Headset-Audiowege, Standortrouting, lÃ¤ngerer Last-/Ausfallbetrieb sowie externe Sicherung und Wiederherstellung bleiben gesondert nachzuweisen. Das Projekt ist kein freigegebener Ersatz einer alleinigen produktiven Notrufzentrale.

Private Betriebsdateien und Migrationsprotokolle sind bewusst nicht im Ã¶ffentlichen Repository enthalten. Der Abgleich verwendet Dateihashes und verÃ¶ffentlicht keine Zugangsdaten oder Betriebsdatenbanken.

## Telefonieprüfung nach Bereitstellung

- Öffentliche Bereitschaftsprüfung: `ready`; nicht authentifizierter Sprach-WebSocket: HTTP 403.
- 25 private Endpunkte `internet01` bis `internet25` geladen; SIP OPTIONS vom privaten API-Relay zu `leitstelle`: 200 OK. Kein Standort-VPN für diesen Geräteweg erforderlich.
- Persönlicher Operatorplatz `operator01` bleibt vorhanden. Der Operator verbindet sein Browsertelefon nach Anmeldung.
- Keine öffentliche Servicerufnummer eingerichtet und kein Anbietertrunk aktiviert. Dafür fehlen die tatsächliche Rufnummer und Anbieterwerte.
- Beim ersten Update war die Bereitschaftsprüfung zu früh; der Rücksetzversuch scheiterte am alten Migrationsimage. Der V0.11-Stand wurde anschließend wieder gestartet und vollständig geprüft. Der Bereitsteller wartet nun auf Bereitschaft und setzt bei einem Anwendungsrollback die Migrationsabhängigkeit nicht erneut in Gang.
- Die neu erzeugte Asterisk-Includedatei ist ohne Zugangsdaten lesbar; die SIP-Module wurden mit `module reload` geladen.
