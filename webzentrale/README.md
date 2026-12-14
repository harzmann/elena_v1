# ELENA Webzentrale – Pilot 0.1

[Pilot öffnen](https://elena.fleeton.info/) · [Bereitstellungsstand](docs/DEPLOYMENT_STATUS.md) · [Schnittstellen](docs/SCHNITTSTELLEN.md) · [Prüfungen](docs/PRUEFUNGEN.md) · [Pico-Anbindung](docs/PICO_ANBINDUNG.md)

Webbasierte Notrufbearbeitung und Anlagenanalyse für höchstens zehn Kunden und insgesamt 25 Geräte. React/TypeScript/Material UI bilden die Oberfläche; FastAPI, PostgreSQL, Asterisk, MQTT und Keycloak/OIDC mit MFA bilden die Serverdienste. Funktionen umfassen Anlagenverwaltung, Rollen und befristete Servicefreigaben, P100-Laborprofil, Browsertelefonie, Kontrollruffristen, Telemetrie, Auswertungen und CSV-/PDF-Berichte. Sprach- und Videoaufzeichnung sind nicht vorgesehen.

Ein Aufzug kann mehrere Geräte besitzen; genau eines wird als Auswertungsquelle ausgewählt, damit Fahrten nicht doppelt gezählt werden. Die Auswahl gilt für den gesamten Berichtszeitraum; ein zeitabhängiger Quellenwechsel ist noch kein Bestandteil dieser Version.

## Lokal starten

Windows mit Python 3.11+, Node und npm:

```powershell
./tools/start-dev.ps1
```

Der Starter installiert Entwicklungsabhängigkeiten unter `%LOCALAPPDATA%/ELENA-Webzentrale`, migriert eine lokale SQLite-Datenbank und legt bei einer neuen Datenbank ausdrücklich simulierte Beispieldaten an. Adresse: `http://127.0.0.1:5173`. Das Entwicklungspasswort liegt ausschließlich in der privaten Laufzeitdatei `dev.env`; dieser Anmeldeweg ist in Produktion gesperrt.

```powershell
./tools/stop-dev.ps1
```

Einmalige Beispieldaten sind kein laufender Gerätesimulator. Ohne weitere Meldungen altert deren Erreichbarkeitsstatus ab.

## Prüfen und bauen

Im Backend eine virtuelle Umgebung verwenden, `pip install -e '.[test,edge]'` und `python -m pytest` ausführen. Tests verwenden eigene Testdatenbanken. Im Frontend: `npm ci`, danach `npm run build`; Browserabläufe liegen unter `frontend/tests`. Der kombinierte isolierte Prüfaufbau wird über `tools/integration.py` gestartet. Keine produktive Datenbank als Testziel verwenden.

Für eine Serverbereitstellung gelten die [Betriebshinweise](docs/BEREITSTELLUNG.md). Images werden auf dem Entwicklungsrechner gebaut und auf den Zielserver übertragen. `tools/bundle.py` erzeugt standardmäßig ein Paket ohne private Konfiguration. Die Option `--with-private` ist ausschließlich für private, geschützte Übertragungen vorgesehen und darf nicht für öffentliche Releases verwendet werden.

## Veröffentlichungsumfang

Enthalten sind Anwendungsquellen, Tests, Abhängigkeitsdateien, generische Compose-/Deploymentvorlagen und öffentliche Dokumentation. Ausgeschlossen sind `.env`, Laufzeitdaten, Schlüssel, Tokens, Gerätezugänge, Datenbanken, echte Betriebsberichte sowie standortspezifische FLEETON-Migrationsunterlagen. Diese bleiben beim Betreiber. Die generischen Vorlagen sind vor Einsatz auf Domain, Netz, Zertifikate, Geräte und Sicherungsziel abzustimmen.

Der laufende Pilot ist nicht als alleinige produktive Notrufzentrale freigegeben. Reale Sprachwege, Standortgeräte, längerer Last-/Ausfallbetrieb und externe Backup-/Restore-Abnahme bleiben erforderlich. Geräte vom Typ Pico/Logger können ausdrücklich ohne Kontrollrufüberwachung betrieben werden; ELENA-Notrufgeräte bleiben kontrollrufpflichtig. Telemetrie ersetzt keinen Kontrollruf.

© 2026 Jörg Harzmann. Die [Projektlizenz](../LICENSE) untersagt kommerzielle Nutzung eigener Materialien ohne vorherige ausdrückliche schriftliche Zustimmung. Drittbestandteile siehe [THIRD_PARTY.md](THIRD_PARTY.md).
