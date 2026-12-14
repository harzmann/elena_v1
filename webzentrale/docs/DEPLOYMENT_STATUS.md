# Bereitstellungsstand – 15. Dezember 2026

- Öffentlicher Pilot: [ELENA](https://elena.fleeton.info/); öffentliche Bereitschaftsprüfung: `ready`.
- Portal V0.12 mit SIP-Anschlussverwaltung, ELENA-Internettelefonie und Servicerufnummern. Anmeldung über Betreiberkonto mit OIDC/MFA.
- Aktuelles Backendimage: `elena-api:current-20261215`. Alle 30 Python-/Migrations-/Konfigurationsdateien im laufenden Image stimmen bytegenau mit den geprüften lokalen Buildquellen überein.
- Aktuelles Webimage: `elena-web:icon-v3`. Der ausgewählte Tag und der rekonstruierte Inhalt des tatsächlichen Docker-Transferarchivs wurden geprüft. Nach Aktivierung stimmen alle neun öffentlich ausgelieferten Dateien mit dem Buildbeleg überein.
- Website-Icon aus `elena-icons-v3.zip`: originales ICO mit 16/32/64 Pixeln, öffentlich unter `/elena-icon-v3.ico`. Die ausgelieferte Datei ist bytegleich mit dem ZIP-Eintrag. [Prüfnachweis](../../docs/WEBSITE_ICON_V3.json).
- Die Prüfsummen beider übertragenen Imagearchive sowie die geladenen Image-Layer und Imagekonfigurationen wurden verglichen. Vor Aktivierung bestanden keine aktiven Asterisk-Kanäle; die vorherige Compose-Datei und ein geprüfter Datenbankdump wurden gesichert.
- API, Worker, Protokolldienst, Asterisk, Caddy, Keycloak, MQTT, PostgreSQL und TURN laufen. Datenbankrevision und private Betriebskonfiguration wurden beibehalten.
- Drei fertige Firmwarevarianten und die vollständige Windows-Auslieferung wurden erneut gegen den aktuellen Quellstand geprüft. [Aktuelles Paket](../../output/ELENA_Aktuell_20261215.zip), [Veröffentlichungsprüfung](../../docs/VEROEFFENTLICHUNG_20261215.json).
- 110 Hosttests bestanden, einer übersprungen; 81 Backendtests bestanden. Die Pico-Prüfung bestand 17 Netzwerkszenarien und 1.790 Parser-/Pufferprüfungen.

Die Repository-Dokumentation und 3D-Ansichten werden getrennt über GitHub Pages veröffentlicht. Private Betriebsdateien, Schlüssel, Register und Betriebsdatenbanken sind nicht Teil der öffentlichen Auslieferung.

Dieser Lauf hat keine Geräte geflasht und keine neue Hardware-, Audio-, AEC-, Standort- oder Langzeitabnahme vorgenommen. Der Stand ist keine Freigabe als alleinige produktive Notrufzentrale. Reale Standort-/Audioabnahmen sowie externe Sicherung und Wiederherstellung bleiben entsprechend den Prüfunterlagen gesondert nachzuweisen.
