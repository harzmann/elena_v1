# ELENA V0.11.2: WLAN-Symbol und Zentralen-IP-Vorschlag

## WLAN-Symbol auf der Zentrale

Das WLAN-Symbol steht rechts oben in der Kopfzeile und bleibt auf Status-, I/O-, Diagnose-, Simulator- und ELENA-Seite sichtbar.

| Anzeige | Bedeutung |
|---|---|
| Grau, kleines Kreuz, „NICHT EINGERICHTET“ | Die notwendige Gerätekonfiguration ist noch unvollständig; ein WLAN-Verbindungsaufbau wurde nicht gestartet. |
| Gelb, „VERBINDET“ | Die Konfiguration ist vorhanden, aber WLAN-Verbindung und gültige IP-Adresse sind noch nicht gemeinsam verfügbar. Das gilt auch beim Wiederverbinden nach Verbindungsverlust. |
| Grün, RSSI in dBm | WLAN ist verbunden und eine IP-Adresse vorhanden. Ein, zwei oder drei grüne Bögen zeigen die Signalstärke; nicht aktive Bögen bleiben grau. |

Die Signalstufen liegen bei mindestens −60 dBm (drei Bögen), −75 bis unter −60 dBm (zwei Bögen) und schwächer als −75 dBm (ein Bogen). Das Symbol bestätigt das lokale WLAN mit IP-Adresse; es ist kein Nachweis einer Internet-, ELENA- oder Notrufverbindung.

## Zentralen-IP im USB-Konfigurationstool

„Zentralen-IP (Sprechstelle)“ ist die Zieladresse der Zentrale für die beiden Sprechstellen. Sie ist nicht die eigene DHCP-Adresse des angeschlossenen Geräts.

- **Zentrale angeschlossen:** Das Feld ist deaktiviert und wird beim Speichern nicht mitgesendet. Die eigene Adressvergabe erfolgt im Reiter Netzwerk.
- **Zentrale verbunden und gültige IP per USB ausgelesen:** Das Tool merkt diese Adresse innerhalb der laufenden Programmsitzung. `0.0.0.0`, Loopback-, Link-Local-, Multicast- und ungültige Adressen werden nicht vorgeschlagen. Auch „Status lesen“ kann den Vorschlag aktualisieren.
- **Neue Sprechstelle angeschlossen:** Bei noch unvollständiger Konfiguration wird ein leeres Zielfeld oder die Werksvorgabe `192.168.77.1` mit der gemerkten Zentralen-IP vorbelegt.
- **Bereits konfigurierte oder individuell adressierte Sprechstelle:** Die vorhandene Zieladresse bleibt erhalten. Der gemerkte Wert wird als Hinweis angeboten und kann mit **„Zentralen-IP übernehmen“** in das Eingabefeld kopiert werden.
- **Speichern:** Erst **„Speichern + Neustart“** schreibt die gewählte Zieladresse in die Sprechstelle. Der Vorschlag allein ändert kein Gerät. Eine reine Statusabfrage überschreibt keine Eingabe.

Vorgehen: Zentrale per USB verbinden, WLAN konfigurieren und neu starten. Nach Aufbau der WLAN-Verbindung erneut verbinden bzw. Status lesen. Danach trennen und die Sprechstellen nacheinander konfigurieren. Der Vorschlag bleibt beim Gerätewechsel erhalten; nach Schließen des Programms wird er verworfen. Vor Übernahme prüfen, dass die Sprechstelle zur zuletzt ausgelesenen Zentrale gehört.

Eine automatische Suche im WLAN ist nicht Teil dieser Funktion. Bei DHCP sollte die Zentralenadresse durch eine Reservierung stabil gehalten werden, da eine gespeicherte Zieladresse einer späteren DHCP-Änderung nicht automatisch folgt.

## Installation und Prüfung

Paket vollständig entpacken und `ELENA-Konfiguration/ELENA-Konfiguration.exe` zusammen mit `_internal` verwenden. Programm und Firmware melden V0.11.2. Für das WLAN-Symbol muss die neue Zentralen-Firmware aufgespielt sein; die IP-Vorschläge funktionieren im neuen Windows-Tool mit bereits auslesbaren älteren Firmwareständen.

Die DIO-Bootloader-Korrektur und die gepufferte Anzeige mit internen DMA-Zwischenpuffern bleiben aktiv. Gerätekonfiguration und ELENA-Sendepuffer werden beim normalen Flashen nicht vollständig gelöscht.

Die Berichte unter `Pruefungen/` trennen Softwaretests, vorberechnete Displayansichten und USB-Prüfung am angeschlossenen Versuchsträger. Die vier WLAN-Zustände wurden anhand des tatsächlichen Zeichencodes mit Beispielzuständen gerendert. Ein realer WLAN- oder DHCP-Wechsel wurde für diese UI-Erweiterung nicht durch Änderung der vorhandenen Netzwerkzugänge erzwungen.
