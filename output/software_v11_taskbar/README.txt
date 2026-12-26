ARCHIVIERTE TESTVERSION - Firmware dieses historischen Pakets ist nicht aktuell freigegeben.
Aktuelle Mini-Beta: Pi107f Ethernet; siehe output/firmware_beta/README.md und FIRMWARE_STATUS.json.

﻿ELENA-Konfiguration V0.11.3 – ELENA-Symbol in der Taskleiste

ZIP vollständig in einen neuen Ordner entpacken. Die bisherige Anwendung
schließen und ELENA-Konfiguration/ELENA-Konfiguration.exe aus diesem Paket
starten. Der Ordner _internal gehört weiterhin zum Programm.

Korrigiert: eigene Windows-AppUserModelID statt Zuordnung zum Python-/Tk-
Interpreter. Das originale ELENA-Icon ist für EXE, Tk-Standardfenster und
beide nativen Fenster-Icon-Größen ausdrücklich gesetzt. App-Kennung und
native Symbole wurden in der gebauten EXE mit Windows-APIs geprüft.

Die Firmware bleibt unverändert auf V0.11.2. Kein erneutes Flashen nötig.
WLAN-Symbol, gepufferte Anzeige, DIO-Bootfix und IP-Vorschläge bleiben erhalten.

Konfiguration an das Gerät senden: Bei der ersten Einrichtung einmal
Verbundschlüssel erzeugen, anschließend Speichern + Neustart wählen.
Nach dem Neustart erneut Verbinden / Lesen anklicken. Den gemeinsamen
Verbundschlüssel auch in beiden Sprechstellen verwenden.

Prüfungen: GUI_Starttest.json enthält die Windows-App-Kennung und den
Vergleich beider nativen Fenster-Icon-Handles; App_Logo_Pruefung.json
bestätigt die originalen EXE-Icon-Bilddaten. Weitere Tests: Pruefungen/.
Die tatsächliche Darstellung eines bereits angehefteten alten Programmstarts
ist nicht durch diese API-Messung geprüft.
