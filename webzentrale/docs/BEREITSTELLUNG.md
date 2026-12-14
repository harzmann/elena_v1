# Bereitstellung der ELENA-Webzentrale

Der Pilot ist unter [elena.fleeton.info](https://elena.fleeton.info/) erreichbar. Diese öffentliche Anleitung enthält generische Voraussetzungen; Betreiberzugänge und standortspezifische Migrationsunterlagen werden nicht veröffentlicht.

1. Linux-Zielserver mit Docker Compose v2, eigener Domain, HTTPS, erforderlichen Firewallfreigaben und ausreichend Ressourcen vorbereiten. Für SIP-Standortgeräte ein eindeutig geroutetes Standortnetz vorsehen. Der Pico-HTTPS-Zugang ist ein eigener, tokenbasierter Anbindungsweg.
2. `python deploy/setup.py init --domain pilot.example.de --public-ip SERVER_IP` lokal ausführen. Die erzeugten `.env`-/Laufzeitdateien enthalten individuelle Geheimnisse und bleiben privat. Den Geräte-CA-Privatschlüssel offline sichern.
3. Frontend lokal bauen, danach die Anwendungsimages gemäß `compose.yaml` lokal erzeugen. Auf dem kleinen Pilotserver wird nicht kompiliert. Images und veröffentlichbare Releasequellen über einen geschützten Verwaltungszugang übertragen.
4. Private Konfiguration getrennt übertragen, Dateirechte setzen, Ports und bestehende Dienste prüfen. Für einen vorgeschalteten Nginx ist `compose.nginx.yaml` vorgesehen; API und Datenbank werden nicht öffentlich freigegeben.
5. Datenbankmigration und Dienste kontrolliert über Compose starten. OIDC/MFA, persönliche Benutzer, Rollen, Geräte und SIP-Arbeitsplätze einrichten. Standard-SIP-Profil erst nach Prüfung der tatsächlichen Audiowege aktivieren.
6. HTTPS-Bereitschaft, Anmeldung, Rollen, Kontrollrufe, Notrufablauf, Rückruf, Telemetrie und Wiederherstellung prüfen. Externe verschlüsselte Sicherungen und deren Überwachung separat einrichten.

Ein vorhandener Betreiberzugang ist Voraussetzung; dieses Repository enthält keine öffentlichen Administrationskennwörter. `deploy/development.env.example` dient nur der lokalen Entwicklung. Port-/VPN-/TURN- und Asterisk-Parameter stehen in den mitgelieferten Vorlagen; ihre Veröffentlichung ist keine standortspezifische Betriebsfreigabe.

Die Softwareauslieferung und die praktische Notruf-/Standortabnahme sind getrennte Schritte. Siehe [Prüfstand](PRUEFUNGEN.md) und [aktueller Bereitstellungsstand](DEPLOYMENT_STATUS.md).
