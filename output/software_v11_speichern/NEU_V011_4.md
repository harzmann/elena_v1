# ELENA V0.11.4 – WLAN-Diagnose

## Installation

Das Paket vollständig entpacken und `ELENA-Konfiguration/ELENA-Konfiguration.exe` zusammen mit dem Ordner `_internal` verwenden. Die bisherige Anwendung vorher schließen. Windows-Anwendung und alle drei Firmwarevarianten tragen Version **0.11.4**.

Die Zentrale benötigt die neue Firmware für die Displaydiagnose. Im USB-Tool den COM-Port wählen, Rolle **zentrale** auswählen und **Firmware auf ausgewählten COM-Port flashen…** verwenden. Nach Abschluss normal ohne BOOT neu starten und **Verbinden / Lesen** wählen. Bereits gespeicherte Einstellungen bleiben beim normalen Flashen erhalten. Die Sprechstellen können mit der zugehörigen Firmware aktualisiert werden; eine WLAN-Diagnoseseite gibt es nur an der Zentrale.

## WLAN einrichten

1. Zentrale per USB verbinden. Unter **Gerät / Audio** die SSID und den gemeinsamen WLAN-Schlüssel eintragen. Das Gerät benötigt ein 2,4-GHz-WLAN; das vorliegende Profil verwendet einen gemeinsamen Schlüssel (WPA2-Personal).
2. Unter **Netzwerk** DHCP oder gültige feste Adressen für das Standortnetz wählen.
3. **Speichern + Neustart** wählen. Nach dem Neustart erneut per USB verbinden und **Status lesen** anklicken.

Ab V0.11.4 startet die WLAN-Verbindung bereits bei gespeicherter SSID und gespeichertem WLAN-Kennwort. Ein fehlender **Verbundschlüssel** verhindert nur die Kopplung der Sprechstellen. Er ist ein eigener Schlüssel und muss für den Sprechstellenbetrieb identisch an allen drei Geräten gespeichert sein. WLAN-Schlüssel und Verbundschlüssel haben unterschiedliche Aufgaben.

Bei der bisherigen Firmware konnte ein fehlender Verbundschlüssel den gesamten WLAN-Start verhindern, obwohl SSID und Kennwort vorhanden waren. Diese Abhängigkeit ist korrigiert. Es wird kein neuer Verbundschlüssel automatisch erzeugt und kein Kennwort verändert.

## Diagnose am Zentralendisplay

**Diagnose → WLAN Diagnose** öffnet die neue Ansicht und startet eine Prüfung. **Erneut pruefen** wiederholt sie, **Zur Diagnose** führt zurück. Die Prüfung beobachtet den Verbindungsaufbau bis zu 18 Sekunden und sucht asynchron nach der konfigurierten SSID. Anzeige und Hauptschleife laufen weiter.

Die Seite zeigt:

- SSID sowie ausschließlich die Information, ob WLAN-Kennwort und Verbundschlüssel gesetzt sind.
- WLAN-Anmeldung und IP-Status als verständlichen Befund mit Handlungshinweis.
- IP-Adresse, Gateway und DNS.
- Sichtbarkeit der konfigurierten SSID, Kanal, Empfangsstärke aus dem Scan und letzten WLAN-Trennungsgrund.

![WLAN verbunden – Beispielansicht aus dem Firmware-Zeichencode](Vorschau/zentrale_central_wifi_diagnostic.png)

Die Abbildung verwendet Beispielwerte und ist kein Foto des angeschlossenen Geräts. Scanwerte gehören zur letzten gestarteten Prüfung. Ein alter Trennungsgrund wird bei erneuter erfolgreicher Anmeldung zurückgesetzt. Bei erfolgreicher Verbindung hat der aktuelle Verbindungsstatus Vorrang vor früheren Fehlern.

| Befund | Nächster Schritt |
|---|---|
| KONFIGURATION | SSID bzw. WLAN-Kennwort per USB speichern. |
| INITIALISIERUNG | Neustart, bei fester IP zusätzlich Netzparameter prüfen. |
| SSID NICHT GEFUNDEN | SSID-Schreibweise, 2,4-GHz-Freigabe, Antenne und Empfang prüfen. Ein Scan ohne Treffer beweist bei schwachem Empfang nicht, dass kein Accesspoint vorhanden ist. |
| ANMELDUNG FEHLER | WLAN-Kennwort und Sicherheitsrichtlinien des Accesspoints prüfen. Der Fehler beweist allein kein falsches Kennwort. |
| WLAN-SICHERHEIT | Gemeinsamen WLAN-Schlüssel/WPA2-Personal und AP-Vorgaben prüfen; Benutzer-/Zertifikatanmeldung wird von diesem Konfigurationsprofil nicht eingerichtet. |
| IP WIRD BEZOGEN / IP FEHLT | Anmeldung am Accesspoint besteht; DHCP-Server, VLAN oder feste IP-Konfiguration prüfen. |
| EMPFANG / ABRISS | Antenne, Entfernung und Accesspoint prüfen. |
| SCAN NICHT VERFUEGBAR | Der Treiber war beschäftigt. Nach dem Verbindungsversuch erneut prüfen. |
| WLAN VERBUNDEN | WLAN-Anmeldung und eigene IP-Adresse sind vorhanden. |
| RUF HAT VORRANG | Diagnose nach dem Gespräch wiederholen. |

Während eines aktiven oder anstehenden Rufs beziehungsweise eines Servicegesprächs wird keine neue Funkdiagnose gestartet. Beginnt ein Ruf während der Diagnose, wird der Scan beendet. Die Diagnose erzwingt keine WLAN-Trennung und ändert keine Einstellungen; auch ein Scan kann kurzzeitig Funkzeit beanspruchen.

## Diagnose über USB

Das Windows-Tool hat zusätzlich die Schaltfläche **WLAN-Diagnose** im Reiter **USB-Konfiguration**. Sie startet dieselbe Prüfung an einer angeschlossenen Zentrale. Den abschließenden Bericht nach etwa 18 Sekunden mit **Status lesen** abrufen; der Bereich `wifi_diagnostics` enthält den Befund. Das Zentralendisplay aktualisiert die Werte selbstständig. Die JSON-Ergebnisse erscheinen in Status-/Protokollausgabe der Anwendung.

Für eigene Werkzeuge: `{"id":1,"cmd":"wifi_diagnose"}` startet die Prüfung; `{"id":2,"cmd":"status"}` liest den Verlauf. Kennwörter und Schlüssel werden nicht ausgegeben. Die vorhandenen Befehle zur Displaydiagnose bleiben erhalten.

## Aussagegrenzen und vorhandene Funktionen

Ein grünes WLAN-Symbol und der Befund WLAN VERBUNDEN bestätigen das lokale WLAN mit IP-Adresse. Internetzugang, DNS-Auflösung, ELENA-TLS-Anmeldung, SIP und P100 werden hierdurch nicht getestet. Diese Funktionen anschließend mit den jeweiligen Tests prüfen. Keine echten Notrufziele für Labortests verwenden.

Die bisherigen Korrekturen bleiben enthalten: DIO-Bootheader, gepufferte Anzeige mit internem DMA-Zwischenpuffer, WLAN-Kopfzeilensymbol, Zentralen-IP-Vorschlag und natives ELENA-App-Icon. Unter `Pruefungen/` liegen getrennte Nachweise für Hosttests und den tatsächlich angeschlossenen Zentralen-Versuchsträger. Die Sprechstellen-Hardware wird durch einen erfolgreichen Zentralentest nicht mitgeprüft.
