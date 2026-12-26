ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

﻿ELENA Labor V0.11.4 – WLAN-Diagnose

Paket vollständig in einen neuen Ordner entpacken. Alte Anwendung schließen.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten; _internal beibehalten.

Firmware und Windows-Tool: V0.11.4. Neue Displayfunktion auf der Zentrale:
Diagnose -> WLAN Diagnose. Anzeige von SSID, Anmeldung, IP, Gateway, DNS,
Empfang, Kanal und Fehlerhinweisen. Keine Ausgabe von Kennwörtern/Schlüsseln.
Die Prüfung läuft asynchron bis zu 18 Sekunden. Rufe haben Vorrang.
USB-Tool: WLAN-Diagnose starten, danach Status lesen für den Befund.

Korrigiert: Ein fehlender Sprechstellen-Verbundschlüssel blockiert nicht mehr
den WLAN-Start. Für die Kopplung der Sprechstellen wird er weiter benötigt.
Es wird kein Schlüssel automatisch angelegt, vorhandene Konfiguration bleibt.

Bedienung und Installation: NEU_V011_4.md. Alle drei Firmwarevarianten sind
im Flashdialog enthalten. Die angeschlossene Zentrale wurde aktualisiert;
Sprechstellen-Hardware wurde nicht geflasht. DIO-Bootfix, DMA-Bildpuffer,
Zentralen-IP-Vorschlag und natives ELENA-App-Icon bleiben enthalten.

Prüfungen: Pruefungen/. Der Hardwarebericht enthält den gemessenen WLAN-
Befund. Die Grafiken unter Vorschau/ verwenden beispielhafte Statuswerte.
WLAN mit IP bestätigt nicht automatisch Internet, ELENA oder P100.
