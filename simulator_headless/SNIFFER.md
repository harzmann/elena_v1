# Sniffer und USB-Service-WLAN · Version 1.6.0

Copyright © 2026 Jörg Harzmann. Stand 17. Dezember 2026.

## Anschließen und starten

Das Menü **Sniffer** erfasst die beiden Empfangsports der diDatatracker-Teststellung.
Der vorhandene USB-Hub verbindet Sniffer und BIGtec-RT3070-WLAN-Stick mit dem Pi.
Für zusätzliche USB-CAN-Geräte bleibt ein eigener Erfassungsweg erforderlich.

1. `sudo apt install python3-serial` installieren und das geprüfte Lab-Paket
   regulär aktualisieren. Die systemd-Unit ergänzt `SupplementaryGroups=dialout`.
   Bei einem manuell gestarteten Dienst muss dessen Benutzer die entsprechenden
   Geräteberechtigungen besitzen. Keine pauschalen `chmod 666` auf USB-Ports.
2. Sniffer und WLAN-Stick anstecken. Im Menü **Sniffer → USB-Ports aktualisieren**
   die beiden unterschiedlichen Ports auswählen. Seriennummer/USB-Ort bei
   gleichen Anzeigen beachten. Keine Ports allein nach VID/PID automatisch öffnen.
3. Beide Richtungen passend benennen und die jeweiligen UART-Parameter einstellen.
   Es gibt keine zugesicherte automatische Parametererkennung. Die UART-Einstellungen
   müssen am konkreten Testgerät auf ihre Wirksamkeit geprüft werden.
4. **Lokal aufzeichnen** wählen und **Empfang starten** drücken. Nach einem
   Programmneustart bleiben Einstellungen erhalten, der Empfang startet aber nicht
   automatisch. Beide Ports müssen zum Start vorhanden und zugänglich sein.
5. **Empfang und Aufnahme beenden** schließt Ports, leert die Speicherwarteschlange
   und markiert die Sitzung als beendet. Ein Dienstneustart schließt alte Sitzungen
   im Aufnahmeverzeichnis beim nächsten Start ab.

Der Monitor führt keine Schreiboperationen und keine Handshake-Steuerung aus.
DTR/RTS werden vor dem Öffnen deaktiviert, Software-/Hardware-Flusssteuerung bleibt
aus. Ein Treiber oder gewöhnlicher USB-Adapter kann beim Öffnen trotzdem Ausgänge
umschalten. Die rein empfangende elektrische Funktion muss die verwendete
TAP-Hardware sicherstellen. Hochohmigkeit und Isolation der Teststellung sind
weiterhin am Datenblatt bzw. durch Messungen zu bestätigen.

## Live-Monitor und Aufnahmen

Kanal A und B erhalten unterschiedliche Farben und eine gemeinsame Zeitleiste.
HEX, ASCII, Richtung und Inhaltsfilter betreffen nur die Darstellung. Nicht
druckbare Bytes erscheinen als Punkt; die Originalbytes stehen vollständig in HEX.
**Anzeige einfrieren**, **Automatisch folgen** und **Liveanzeige leeren** ändern
die Aufnahme nicht. Die Livehistorie hält 1500 Einträge; der Pi hält 512 Einträge
für das inkrementelle Browser-Polling vor. Verpasste Liveeinträge werden getrennt
von Aufnahmeverlusten gezählt. Ein Seitenwechsel beendet die Erfassung nicht.

Ein Empfangsrahmen endet an der eingestellten Host-Pause oder spätestens bei
4096 Byte. USB-Latenzen begrenzen die Aussagekraft: Die Zeitstempel stammen vom
Host beim ersten Lesen eines Rahmens, nicht von jeder einzelnen Leitungskante.
Die UI sortiert nach dieser Zeit, die Sequenznummer zeigt die Reihenfolge der
Rahmenübergabe. Der angezeigte Abstand bezieht sich auf die aktuell gefilterten
Zeilen. Eine genaue elektrische Reihenfolge sehr naher A/B-Ereignisse kann daraus
nicht abgeleitet werden. Aufnahmen behalten monotone Nanosekunden und UTC-Epochzeit;
Uhrkorrekturen verändern den monotonen Zeitbezug nicht.

Aufnahmen liegen separat unter `/var/lib/elena-simulator/sniffer/recordings.sqlite3`.
Die Aufnahme besitzt ein nominelles Gesamtlimit von 64 MiB mit höchstens einem
zusätzlichen Schreibbatch und SQLite-Verwaltungsseiten. Mindestens 16 MiB freie
SD-Reserve werden vor jedem Batch geprüft. Der Empfangsthread schreibt nicht auf
SD: Eine begrenzte Warteschlange mit 256 Rahmen versorgt den Speicherschreiber.
Es gibt keinen Anspruch auf beliebige verlustfreie Maximaldatenraten.

Bei voller Warteschlange werden verworfene Aufnahmerahmen gezählt; die Zähler
werden mit Schreibbatches und beim ordentlichen Beenden in der Sitzung gespeichert.
Fehlende Sequenzen und die Sitzungszähler machen Verluste sichtbar. Bei vollem
Aufnahmespeicher oder Schreibfehler wird ein Fehler angezeigt, während Liveempfang
weiterlaufen kann; weitere ungespeicherte Rahmen werden gezählt. Bei Stromausfall
können die noch nicht bestätigten RAM-Rahmen und jüngste Verlustzähler fehlen.
Die Aufnahme wird nicht automatisch auf Kosten alter Mitschnitte fortgesetzt.

Unter **Lokale Aufnahmen**:

- Öffnen und seitenweise in 200er-Blöcken ansehen; das Ansichtsfenster bleibt begrenzt.
- CSV oder TSV mit vollständigen HEX-Originaldaten herunterladen. Der Export
  endet am Datenstand zu Beginn des Downloads; aktive Aufnahmen werden nicht endlos
  weiter exportiert. Die Sitzungseinstellungen stehen in der Aufnahmeliste/API.
- Nach Ende der Erfassung Aufnahmen einzeln mit Bestätigung löschen. Der freigegebene
  SQLite-Speicher wird zurückgewonnen. Vorher benötigte Daten exportieren.

Der ELENA-Ausfallpuffer bleibt ein anderer Datenbestand. Snifferdaten werden
nicht an ELENA übertragen. Es werden keine Payloads in allgemeine Diagnose-Logs
geschrieben. Aufzeichnungen sind über das vorhandene Webkonto zugänglich.

## USB-Unterbrechungen

Wiederverbinden ist standardmäßig aus. Optional werden je Kanal eine feste Zahl
von Versuchen und ein Abstand gewählt. Es wird nur derselbe konfigurierte Port
erneut geöffnet, kein beliebiger anderer USB-Adapter. Rückkehrende Geräte mit
anderem Portnamen erfordern Stoppen, Aktualisieren und einen neuen Start.
Unterbrechung und erfolgreiche Wiederverbindung erscheinen als GAP-Ereignisse;
die verlorene Datenmenge während des USB-Ausfalls ist unbekannt. Eine laufende
Aufnahmesitzung bleibt bei erfolgreicher Wiederverbindung erhalten.

## Service-AP mit dem BIGtec RT3070

Voraussetzung ist ein vom Kernel erkannter WLAN-Stick mit AP-Unterstützung sowie
ein laufender NetworkManager. Das Werkzeug ist für Raspberry Pi OS mit
NetworkManager ausgelegt. Ältere Systeme mit dhcpcd/hostapd werden nicht automatisch
umgestellt. Ein solcher Wechsel kann Fernzugriff unterbrechen und muss am
konkreten System gesondert vorbereitet werden.

Auf dem Pi, bei Bedarf über Ethernet bzw. lokale Konsole:

```sh
sudo apt install network-manager iw dnsmasq-base
nmcli device status
iw list
sudo python3 /opt/elena-simulator/service_ap.py --interface wlan0
sudo python3 /opt/elena-simulator/service_ap.py --interface wlan0 --apply
```

`wlan0` durch den tatsächlichen Dongle-Namen ersetzen. Die reine Prüfung ändert
keine Konfiguration. Für den RT3070 wird typischerweise `rt2800usb` erwartet;
USB-ID, Treiber und gegebenenfalls benötigte Ralink-Firmware am Testgerät prüfen.
Bei fehlender Firmware das passende Paket des verwendeten Raspberry-Pi-OS-
Releases installieren. WLAN-Land muss korrekt konfiguriert sein, Funk darf nicht
per rfkill gesperrt sein. Ein Treibername allein beweist keinen funktionierenden AP.

`--apply` prüft AP-Fähigkeit und Netzüberlappung, fragt das WLAN-Passwort zweimal
verdeckt ab und legt nur das eigene NetworkManager-Profil an:

| Einstellung | Standard |
|---|---|
| SSID | ELENA-Service |
| WPA2 | WPA-PSK, RSN, CCMP; eigenes Passwort mit 8–63 zugelassenen Zeichen |
| Frequenz/Kanal | 2,4 GHz, Kanal 6; alternativ `--channel 1` oder `--channel 11` |
| Adresse | 192.168.77.1/24; alternativ z. B. `--address 192.168.88.1/24` |
| DHCP | Durch NetworkManager im Modus `shared` |
| Neustart | Automatischer Verbindungsstart, an die MAC des Dongles gebunden |
| Weboberfläche | http://192.168.77.1:8080 |

Mit `--ssid ELENA-Service-Labor` ist ein eigener Name möglich. Das WLAN-Passwort
wird nicht in die Shell-Kommandozeile oder die Web-Statusantwort geschrieben.
NetworkManager speichert es im rootgeschützten Profil; ein voriger Stand wird
beim erneuten Einrichten rootgeschützt als `.previous` gesichert.
WLAN-Zugang und bestehendes Webpasswort bleiben getrennt.

Der `shared`-Modus kann Internetzugang per NAT über eine vorhandene
Upstream-Verbindung bereitstellen. Dies ist kein isoliertes Gastnetz. Er ersetzt
keine bestehende Ethernet-Verbindung und setzt für das AP-Profil keine Default-
Route. ELENA und Zeitabgleich nutzen weiterhin die vorhandene Upstream-Verbindung.
Ohne Upstream bleiben lokale Webbedienung und Aufnahme erreichbar; ein Android-
Gerät kann „WLAN ohne Internet“ melden. Dann ausdrücklich verbunden bleiben.

Abschalten und automatischen Start deaktivieren:

```sh
sudo python3 /opt/elena-simulator/service_ap.py --interface wlan0 --disable
```

Bei späterer Aktivierung erneut `--apply` ausführen. Die Webseite **Service-AP**
zeigt Status, SSID, Adresse und erkannte WLAN-Interfaces; sie besitzt keine
Root-Rechte zum Ändern der Netzkonfiguration. Netzänderungen nicht über die
gerade betroffene WLAN-Verbindung durchführen. Ein aktiver, ausreichend
dimensionierter USB-Hub kann bei Pi 1, WLAN-Stick und Sniffer nötig sein;
Rückspeisung und Unterspannung prüfen.

## Vergleich zur GitHub-Referenz und Prüfstand

Funktionsreferenz: [DSD TECH diSerial](https://github.com/dsdtech-official/diSerial),
Quellstand `b9f9cee6c6ac3147b20f5a3331b25983c4f3f9ab` vom Abruf am 17.12.2026.
Gelesen wurden README, SECURITY sowie UART-Einstellungen, serieller Empfang
und Idle-Gap-Framing. Die Lab-Implementierung ist eigener Python-/React-Code;
es wurde kein C#-Code und keine .NET-Laufzeit übernommen.

Übernommen als Funktionsprinzip: zwei Ports, getrennte Einstellungen, gemeinsame
farbige Zeitleiste, HEX/ASCII, Zeitdifferenzen, lokale Aufnahmen, CSV/TSV,
begrenzte optionale Wiederverbindung. Der Menüpunkt ist ein empfangender Sniffer;
Terminalbetrieb, Senden, zeitgesteuerte Telegramme, Sendemakros, Autoantworten
und Ausgangsleitungen sind hier nicht implementiert. Auch automatische
Baudratenerkennung und CAN-Rohsniffing sind nicht Teil dieses RS232-Menüs.

Softwaretests verwenden virtuelle Empfangsports mit bekannten Originalbytes.
Hardwareabnahme mit der Teststellung und dem RT3070 steht noch aus: Treiber,
Pinbelegung/Handshake-Durchgang, wirksame UART-Einstellungen, reale Last,
Eingangsimpedanz/Isolation, USB-Versorgung, Android-WLAN/DHCP und ein Dauerlauf
parallel zu 16 Aufzügen und ELENA sind am Pi zu prüfen.

NetworkManager-Referenzen:
[nmcli](https://networkmanager.dev/docs/api/latest/nmcli.html),
[IPv4 shared](https://networkmanager.dev/docs/api/latest/settings-ipv4.html).

## Vorbereitetes Installationsimage 1.6.1: LM816 oder RT3070

Das private Image enthält zusätzlich zum Sniffer die USB-WLAN-Unterstützung für
LM816 (`0bda:8179`, RTL8188EUS) und BIGtec RT3070 (`148f:3070`). Ein Stick reicht.
Das portable Profil **ELENA-Service** ist beim Systemstart automatisch aktivierbar
und nicht an die MAC eines einzigen Sticks gebunden. DHCP und Webzugang liegen
unter **http://192.168.77.1:8080**. Das individuelle WLAN-Passwort steht ausschließlich
in der privaten `ZUGANGSDATEN.txt` beim Image. Das Webkonto bleibt zusätzlich nötig.

Für dieses Image wird Deutschland als WLAN-Regulierungsland voreingestellt. Bei
Betrieb in einem anderen Land die Einstellung vor der Funknutzung passend ändern.
Die Bootkonfiguration aktiviert WLAN und hebt eine gespeicherte WLAN-Softsperre
auf. Ethernet bleibt der vorhandene Upstream. Werden beide Sticks angesteckt,
aktiviert NetworkManager das eine AP-Profil auf einem geeigneten Stick; für einen
gezielten Test die Schnittstelle explizit mit `nmcli connection up uuid
 e77ac5f2-340a-4f34-9919-917a09bb3afe ifname wlan0` wählen. Normalbetrieb mit nur
einem der beiden Sticks vermeidet eine unklare Auswahl.

LM816: Der Standardtreiber `rtl8xxxu` im Kernel **6.12.119+rpt-rpi-v6** meldet für
diesen Chip keinen AP-Modus. Das Image ergänzt daher einen für genau diesen
Kernel gebauten ARMv6-Treiber **8188eu**. Die Auswahl erfolgt vor `rtl8xxxu`; der
Standardtreiber bleibt erhalten. Der RT3070 verwendet weiterhin **rt2800usb**
und `rt2870.bin` aus dem Firmwarepaket. Kernelupdates erfordern eine erneute
Treiberprüfung und gegebenenfalls einen Neubau des externen Moduls. Das ist
kein universelles Treiberpaket für andere Pi-Kernel oder CPU-Architekturen.

Die LM816-Quelle ist auf Commit `2d93b74367ce42a96b8f75df303513d89dd0594b` aus
https://github.com/gglluukk/rtl8188eus festgelegt. Eine eng begrenzte Anpassung
berücksichtigt den in Raspberry Pi 6.12.119 zurückportierten `net_device`-Parameter
des cfg80211-Monitor-Callbacks. Es werden keine inkompatiblen Zeigerwarnungen
unterdrückt. Quelle, GPL-2-Lizenz, Archivprüfsumme und Buildangaben liegen im
Image unter `/usr/src/elena-lm816` und `/usr/share/elena-image`.

**Service-AP** prüft die angebotenen Interface-Modi des zugehörigen Kernel-PHYs
und die AP-Eigenschaft von NetworkManager. Eine Angabe bei den unterstützten
TX-Frame-Typen allein wird ausdrücklich nicht als AP-Unterstützung gewertet.
Die Anzeige dieser Fähigkeiten ersetzt noch keinen WPA2-/DHCP-Funktionstest.


### WLAN-AP über die Weboberfläche (ab 1.6.2)

Im Menü **Service-AP / WLAN-AP** lassen sich Schnittstelle, SSID, WPA2-Passwort,
Kanal (1/6/11), private IPv4-Adresse mit /24 und Aktivierung einstellen.
**Standard: ELENA-Service, elena123, 192.168.77.1/24, Kanal 6.**
Ein leeres Passwortfeld erhält das bisherige Passwort; bei der ersten Einrichtung
gilt elena123. Bestehende Installationen erhalten beim Update kein neues Passwort.
Passwörter benötigen 8–63 Zeichen aus A–Z, a–z, 0–9 und !@#$%&*+_.=-.
Nach dem Anwenden ggf. WLAN am Android-Gerät neu verbinden und
http://192.168.77.1:8080 öffnen. Das Webkonto bleibt erforderlich.

Die Webanwendung besitzt keine Root-Rechte. Eine systemd-Pfadüberwachung startet
einen begrenzten, manifestgeprüften Helfer für das feste Service-AP-Profil.
Passwörter erscheinen weder in Statusantworten noch in Protokollmeldungen.
Bei einem Fehler wird ein bestehendes Profil zurückgesetzt. Ethernet bleibt erhalten.
Der WLAN-Stick muss AP-Betrieb in Kernel und NetworkManager unterstützen.
