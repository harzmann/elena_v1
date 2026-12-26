ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

﻿ELENA Labor V0.11.5 – Gemeinsame Speicherleiste und RGB-SDK

Paket vollständig in einen neuen Ordner entpacken. Alte Anwendung schließen.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten; _internal beibehalten.

Die gemeinsame Schaltfläche Speichern + Neustart steht oben rechts neben
Trennen, oberhalb aller Einstellungs-Tabs. Sie überträgt alle Einstellungen
für das angeschlossene Gerät zusammen. Danach erneut verbinden.

Windows-Tool und Zentrale: V0.11.5. Sprechstellen: unverändert V0.11.4.
Die neue Speicherleiste benötigt keinen Firmwarewechsel. Die Anzeigeänderung
der Zentrale benötigt die neue Zentralen-Firmware aus diesem Paket.

RGB-Anzeige: SDK neu gebaut mit PSRAM-XIP und internem RGB-Interruptpfad,
damit interne Flash-Schreibvorgänge den Bildspeicher nicht mehr sperren.
TLS-Speicher im externen RAM entlastet den internen Speicher.
Der HTTPS-Telemetrieworker läuft auf Kern 1 und gibt regelmäßig Rechenzeit
frei. Der Watchdog bleibt eingeschaltet.
Simulator, Telemetrie und Displayaktualisierung bleiben eingeschaltet.
Kein vollständiges Löschen von Flash oder Konfiguration erforderlich.

Bedienung: NEU_V011_5.md. Nachweise: Pruefungen/. Der Hardwarebericht
belegt Laufzeit und tatsächlich aktive SDK-Optionen. Das ruhige Display
wurde zusätzlich vom Anwender bei laufender Telemetrie bestätigt.
DIO-Bootfix, WLAN-Diagnose, IP-Vorschläge und ELENA-App-Icon bleiben erhalten.
