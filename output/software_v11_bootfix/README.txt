ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

﻿ELENA Labor V0.11.1 – Bootfix und gepufferte Anzeige

ZIP vollständig in einen neuen Ordner entpacken.
ELENA-Konfiguration/ELENA-Konfiguration.exe starten; _internal beibehalten.

Behoben: Das frühere Flashprogramm setzte den Bootloader-Header fälschlich
auf QIO. Das verursachte die Neustartschleife mit ets_loader.c 78.
Das neue Programm flasht alle drei Rollen mit korrektem DIO-Bootheader.
Flashgrößen und QIO-/OPI-Laufzeitkonfiguration bleiben passend zu den Boards.

Die neue Zentralen-Firmware V0.11.1 zeichnet die Oberfläche zuerst in einen
separaten PSRAM-Bildpuffer. Die Display-DMA sieht dadurch nicht mehr das
Löschen und einzelne Aufbauen aller grafischen Elemente.
Zwei weitere Puffer mit jeweils zehn Bildzeilen im internen RAM stabilisieren
die RGB-Ausgabe bei gleichzeitigen PSRAM-Zugriffen während der Bildaktualisierung.

Beim verbundenen Versuchsträger wurden Bootloader und anschließend die neue
Zentralen-Firmware bereits aufgespielt und per USB geprüft. Für weitere
Flashvorgänge dieses neue Tool verwenden; ältere EXE-Dateien können den
QIO-Startfehler erneut erzeugen. Die bestehenden Gerätezugänge wurden nicht
zurückgesetzt. Keine zusätzliche vollständige Flash-Löschung durchführen.

Alle drei Firmwarevarianten liegen unter firmware/ und zugleich im Tool.
Details: BOOTFIX.md. Messungen und Testberichte: Pruefungen/.
Zentrale: Touch-LCD-4.3B; Stationen: Touch-AMOLED-1.32.
Icons V3 und das hochauflösende Original-Logo bleiben enthalten.
