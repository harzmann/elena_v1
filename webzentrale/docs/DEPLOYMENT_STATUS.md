# Bereitstellungsstand – 14. Dezember 2026

- Öffentlicher Pilot: [https://elena.fleeton.info/](https://elena.fleeton.info/).
- Anwendungsstand: Pilot 0.1 mit Pico-Direktanbindung und ELENA-Branding. Anmeldung erfolgt über ein Betreiberkonto mit OIDC/MFA.
- Die aktuellen 22 Python-Anwendungs-/Migrationsdateien wurden mit dem laufenden API-Image verglichen: keine Unterschiede.
- Die neun lokal gebauten Webdateien wurden mit dem bereitgestellten Web-Image verglichen: keine Unterschiede.
- API, Worker, Protokolldienst, Asterisk, Caddy, Keycloak, MQTT, PostgreSQL und TURN wurden laufend vorgefunden. Der einmalige Migrationsdienst gehört nicht zu den dauerhaft laufenden Diensten.
- Die Repository-Dokumentation und 3D-Ansichten werden getrennt über GitHub Pages veröffentlicht. Der öffentliche Pilot wird über Docker Compose betrieben.

Der Stand enthält keine praktischen Abnahmen für den vollständigen Standortbetrieb. Reale Geräte-/Headset-Audiowege, Standortrouting, längerer Last-/Ausfallbetrieb sowie externe Sicherung und Wiederherstellung bleiben gesondert nachzuweisen. Das Projekt ist kein freigegebener Ersatz einer alleinigen produktiven Notrufzentrale.

Private Betriebsdateien und Migrationsprotokolle sind bewusst nicht im öffentlichen Repository enthalten. Der Abgleich verwendet Dateihashes und veröffentlicht keine Zugangsdaten oder Betriebsdatenbanken.
