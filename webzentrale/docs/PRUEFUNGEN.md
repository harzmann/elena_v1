# Prüfstand der Webzentrale

Die Pilotentwicklung umfasst automatisierte Backend-, Rollen-/Berechtigungs-, P100-/SIP-, Telemetrie- und Browserprüfungen. Der isolierte Integrationsaufbau verwendet zehn Kunden, 25 Geräte, zwei SIP/RTP-Testverbindungen und fünf Portal-/Live-Clients sowie einen PostgreSQL-Restore auf einer frischen Testinstanz. Diese Prüfungen sind keine Standort- oder Langzeitabnahme.

Die aktuellen Tests werden aus `backend/tests` und `frontend/tests` ausgeführt. `tools/integration.py` erstellt ein eigenes Testnetz; `tools/deployment_smoke.mjs` erwartet ausdrücklich ein privat provisioniertes, entfernbares Testkonto. Keine Betriebskennwörter oder Gerätetokens in Tests eintragen oder veröffentlichen. Die öffentliche Publikation enthält keine echten Betriebsdaten oder Anmeldeprotokolle.

Für Pico V1.5 prüfen die mitgelieferten Hosttests Konfiguration, HTTPS-Antwortparser, persistente Warteschlange und Wiederanlauf einschließlich unterbrochener Schreibvorgänge. Die Windows-Konfigurations- und RTC-Helfer besitzen eigene Selbsttests. Eine erfolgreiche Softwareprüfung ersetzt keine physische Funk-/TLS-/SD-/Displayprüfung.

Vor echtem Standortbetrieb bleiben insbesondere erforderlich:

- Reale Audio- und Headsetwege einschließlich zweier gleichzeitiger Browsergespräche.
- Gerätezertifikate, Standortpeers, eindeutige SIP-Geräteadressen und tatsächliche Steuerungsregister.
- Längerer gemeinsamer Last-, Ausfall- und Wiederanlaufbetrieb.
- Externe verschlüsselte Sicherung, Restore und dokumentierte RPO/RTO.
- Vollständiger realer Notrufablauf und Vergleich mit der vorgesehenen Leitstelle.

Der aktuelle Software-/Bereitstellungsabgleich steht in [DEPLOYMENT_STATUS.md](DEPLOYMENT_STATUS.md). Historische Laborergebnisse und CAD-Prüfberichte sind entsprechend ihrer jeweiligen Revision zu beurteilen.

## Veröffentlichungsprüfung am 14. Dezember 2026

Die veröffentlichten Backend-Quellen bestehen 49 Tests. Eine Starlette-/HTTPX-DeprecationWarning bleibt als Abhängigkeitshinweis bestehen; sie ist kein Testfehler. Der Quellabgleich mit API-/Web-Image des Piloten zeigt keine Unterschiede; die öffentliche Bereitschaftsprüfung antwortet mit HTTP 200.

Die erneute portable Pico-Prüfung besteht 1.790 Netzwerk-, Konfigurations- und Journalprüfungen. Sie arbeitet mit simulierten Dateien/Antworten und ist keine physische Funk-/TLS-/SD-Abnahme.

Die erneute Labor-Regressionsprüfung besteht alle 70 Tests des gemeinsamen C++-Kerns und des PC-Simulators. Sie ist keine vollständige MCU-/Peripherie- oder Akustikabnahme. Zusammenfassung: [Veröffentlichungsprüfung](../../docs/VEROEFFENTLICHUNG_V04.json).
