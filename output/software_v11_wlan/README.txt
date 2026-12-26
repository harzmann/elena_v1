ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

﻿ELENA Labor V0.11.2 – WLAN-Symbol und Zentralen-IP-Vorschlag

ZIP vollständig in einen neuen Ordner entpacken. Windows-Programm:
ELENA-Konfiguration/ELENA-Konfiguration.exe; _internal beibehalten.

Zentrale: WLAN-Symbol auf allen Seiten. Grau = noch nicht eingerichtet,
Gelb = Verbindung/IP fehlt, Grün = verbunden, Bögen = Signalstärke.
Das Symbol zeigt nicht die Erreichbarkeit von Internet oder Notrufzentrale.

USB-Tool: Zentralen-IP-Zielfeld an der Zentrale gesperrt. Eine tatsächlich
ausgelesene, gültige Zentralen-IP wird für diese Programmsitzung gemerkt.
Bei neuen Sprechstellen wird sie vorgeschlagen. Vorhandene individuelle
Zieladressen bleiben erhalten; Übernehmen erfolgt bewusst über die Schaltfläche.
Erst Speichern + Neustart schreibt die Einstellung in eine Sprechstelle.

Die angeschlossene Zentrale wurde bereits auf V0.11.2 aktualisiert.
Alle drei aktuellen Firmwarevarianten liegen unter firmware/ und zugleich
im Flashdialog. DIO-Bootfix, Zeichenpuffer und DMA-Puffer bleiben enthalten.
Für spätere Flashvorgänge dieses aktuelle Tool verwenden.

Bedienung der Neuerungen: NEU_V011_2.md. Beispielansichten: Vorschau/.
Prüfungen: Pruefungen/. Die WLAN-Zustände wurden aus Beispielwerten gerendert;
vorhandene WLAN-Zugänge wurden dafür nicht geändert. Sprechstellen-Hardware
wurde bei diesem Update nicht geflasht oder neu geprüft.
