# Installationsanleitung – Raspberry Pi 1 Model B

Version 1.6.3 · Stand 16. Dezember 2026 · Copyright © 2026 Jörg Harzmann

## 1. Voraussetzungen

Raspberry Pi 1 Model B mit 256 oder 512 MB RAM, SD-Karte, geeignete Stromversorgung
und Ethernet-Verbindung. Das ursprüngliche Model B verwendet eine große SD-Karte;
eine microSD-Karte benötigt einen SD-Adapter. Es hat kein eingebautes WLAN.
Für diese Anleitung wird Ethernet verwendet. RTC, Display und zusätzliche SD-Module
sind nicht erforderlich. Der vorhandene SD-Datenträger enthält Betriebssystem und Puffer.

Verwende **Raspberry Pi OS Lite (32-bit)** für den Pi 1. Kein 64-bit-Image und kein
normales Debian-armhf-Image voraussetzen: Der Pi 1 hat einen ARMv6-Prozessor.
Wähle im Imager ausdrücklich ein für den Raspberry Pi 1 geeignetes 32-bit-System.

## 2. SD-Karte und SSH vorbereiten

Im Raspberry Pi Imager:

1. Raspberry Pi 1 und Raspberry Pi OS Lite **32-bit** auswählen.
2. SD-Karte auswählen. Das Schreiben des Betriebssystems löscht deren bisherigen Inhalt.
3. Hostname beispielsweise `elena-sim`, eigenen Benutzernamen und Passwort festlegen.
4. SSH aktivieren, vorzugsweise mit deinem SSH-Schlüssel.
5. Image schreiben, Karte einsetzen, Ethernet und Strom anschließen.

Im Router die IP-Adresse ermitteln und möglichst eine feste DHCP-Zuordnung einrichten.
Per PowerShell oder Terminal verbinden; `BENUTZER` und `PI-IP` ersetzen:

```sh
ssh BENUTZER@PI-IP
```

## 3. Abhängigkeiten und Uhrzeit

Auf dem Pi:

```sh
sudo apt update
sudo apt install -y python3 python3-serial g++ ca-certificates unzip sqlite3 systemd-timesyncd iproute2 kmod
sudo timedatectl set-timezone UTC
sudo timedatectl set-ntp true
timedatectl status
python3 --version
uname -m
```

Python muss mindestens 3.9 sein. Auf dem Pi 1 ist typischerweise `armv6l` zu sehen.
Die Systemuhr bleibt UTC; die Verkehrsprofile rechnen Europe/Berlin einschließlich
Sommerzeit selbst um. `System clock synchronized: yes` zeigt eine gültige Synchronisation.
Im abgeschotteten LAN kann für systemd-timesyncd ein lokaler NTP-Server eingerichtet
werden. Ohne gültige Zeit wartet der Tagesbetrieb; der Dauerbetrieb funktioniert weiter.

## 4. Paket übertragen und prüfen

Das ZIP und seine `.sha256`-Datei auf dem Entwicklungsrechner in demselben Verzeichnis
ablegen. In PowerShell, mit ersetzten Verbindungsdaten:

```powershell
scp .\Aufzugssimulator_RPi1_Headless_16_V1_6_3.zip BENUTZER@PI-IP:~/
scp .\Aufzugssimulator_RPi1_Headless_16_V1_6_3.zip.sha256 BENUTZER@PI-IP:~/
```

Auf dem Pi:

```sh
cd ~
sha256sum -c Aufzugssimulator_RPi1_Headless_16_V1_6_3.zip.sha256
mkdir -p ~/elena-headless-1.6.3
unzip Aufzugssimulator_RPi1_Headless_16_V1_6_3.zip -d ~/elena-headless-1.6.3
cd ~/elena-headless-1.6.3
python3 verify_release.py
sudo python3 install.py --install
```

Das Kompilieren auf dem alten Pi kann einige Minuten benötigen. Der Installer:

- prüft zuerst alle Paketdateien und eingebetteten HTML-/JavaScript-Identitäten;
- kompiliert den nativen Kern auf dem Zielgerät und prüft die fertige ELF-Bibliothek;
- installiert nach `/opt/elena-simulator`;
- legt den eingeschränkten Dienstbenutzer `elena-simulator` an;
- speichert Einstellungen und SQLite unter `/var/lib/elena-simulator`;
- setzt bei der Erstinstallation das Weblogin auf `admin` / `elena123`;
- aktiviert und startet `elena-simulator.service`.

**Standard-Webpasswort: `elena123`.** Der Benutzername lautet `admin`.
Das Passwort wird als gesalzener PBKDF2-Hash gespeichert. Gerätetoken müssen für die
Übertragung lokal verfügbar sein; Konfiguration und Datenverzeichnis sind nur für den
Dienstbenutzer und root zugänglich. Die Web-API gibt Gerätetoken nicht zurück.

## 5. Weboberfläche und ELENA einrichten

Im Browser des PCs oder Smartphones `http://PI-IP:8080` öffnen und anmelden.
Der Pi benötigt selbst keinen Browser. Node.js und React müssen dort nicht installiert werden.

In ELENA für jeden der 16 virtuellen Aufzüge eine **eigene virtuelle Anlage und ein
eigenes Gerät** anlegen. Als Typ Pico oder Datenlogger verwenden; keine echten
Notrufkennungen oder realen Anlagen für den Versuch wiederverwenden. Bei reinen
Simulatorgeräten die Kontrollrufüberwachung passend deaktivieren. Die Telemetrie wird
mit `source=simulator` und `quality=simulated` übertragen.

Für jedes Gerät die Geräte-UUID und das zugehörige Gerätetoken notieren. Ein
Benutzer-Login-Token der Webzentrale ersetzt das Gerätetoken nicht.

Empfohlene Einrichtungsreihenfolge:

1. In der Flottenansicht **Alle beenden** wählen.
2. Unter **ELENA-Verbindung** die HTTPS-Basisadresse ohne `/api/v1` eintragen,
   beispielsweise `https://elena.example.de`, und speichern.
3. Je Aufzug die Karte wählen und **Einstellungen öffnen** anklicken. Auf der eigenen,
   größeren Konfigurationsseite Geräte-ID und Gerätetoken eintragen sowie Profil,
   Zeitbasis, Auslastung und Startwert einstellen. Über **Aufzug auswählen** kannst du
   direkt zum nächsten Gerät wechseln. Änderungen jeweils vorher speichern.
4. Bei Bedarf Autostart aktivieren. Dann **Alle starten** wählen.
5. Prüfen, ob alle eingerichteten Geräte nach einer Übertragung `verbunden` melden,
   der Bestätigungszähler steigt und in ELENA 16 getrennte Datenströme erscheinen.

TLS-Zertifikate werden geprüft. Bei einer privaten Zertifizierungsstelle deren
CA-Zertifikat auf dem Pi installieren oder `ca_file` in der Konfiguration setzen.
Es gibt keinen Schalter zum Abschalten der Zertifikatsprüfung.

## 6. Dienst verwalten

```sh
systemctl status elena-simulator --no-pager
sudo journalctl -u elena-simulator -n 100 --no-pager
sudo systemctl restart elena-simulator
sudo systemctl stop elena-simulator
sudo systemctl start elena-simulator
```

**Web-Beenden** leert den Personenbestand des gewählten Laufs, lässt Dienst und
Übertragungspuffer aber bestehen. **Dienstneustart** beginnt neue Simulationsläufe;
deren Autostart folgt der gespeicherten Konfiguration. Noch unbestätigte Meldungen
alter Läufe behalten ihre ursprünglichen Kennungen und werden weiter übertragen.

Passwort ändern:

```sh
sudo systemctl stop elena-simulator
sudo -u elena-simulator python3 /opt/elena-simulator/app.py --set-password
sudo systemctl start elena-simulator
```

## 7. Zugriff außerhalb des lokalen Netzes

Die lokale Weboberfläche ist HTTP mit Passwortanmeldung. Für Fernzugriff einen
SSH-Tunnel verwenden, statt Port 8080 ins Internet freizugeben:

```sh
ssh -L 18080:127.0.0.1:8080 BENUTZER@PI-IP
```

Dann `http://127.0.0.1:18080` öffnen. Die Verbindung vom Pi zur ELENA-Zentrale
verwendet unabhängig davon HTTPS.

## 8. Puffer, Datensicherung und Updates

Standardmäßig stehen 32 MiB Nutzdaten beziehungsweise höchstens 65.536 Meldungen
für unbestätigte Übertragungen bereit. Die lokale Historie ist auf 16 MiB Nutzdaten
begrenzt; SQLite-Seiten und Indizes benötigen zusätzlich Platz. Mehr dazu im Handbuch.

Eine konsistente Sicherung des Journals ist auch bei laufendem Dienst möglich:

```sh
sudo sqlite3 /var/lib/elena-simulator/journal.sqlite3 ".backup '/root/elena-journal-backup.sqlite3'"
sudo cp /var/lib/elena-simulator/config.json /root/elena-config-backup.json
```

Die Sicherung der Konfiguration enthält Gerätetoken und ist vertraulich aufzubewahren.

Für ein Update ein neues vorbereitetes Release in ein **neues** Verzeichnis entpacken,
prüfen und dessen Installer starten. Einstellungen und Puffer werden übernommen.
Die vorherige Anwendung bleibt unter `/opt/elena-simulator.previous` erhalten.
Vor dem nächsten Update muss dieses frühere Anwendungsverzeichnis archiviert werden.
Die Daten unter `/var/lib/elena-simulator` bleiben davon getrennt.

## 9. Abnahme am eigenen Pi

1. Alle 16 Aufzüge im Dauerbetrieb starten, Zeitstatus und Webbedienung prüfen.
2. Einen Aufzug pausieren; nur dessen Personen und Bewegung müssen einfrieren.
3. Ethernet kurz trennen: Simulation läuft weiter, Ausfallpuffer steigt.
4. Ethernet wieder verbinden: Bestätigungen steigen, Rückstand wird abgearbeitet.
5. Dienst mit gefülltem Puffer neu starten: gespeicherte Meldungen bleiben erhalten.
6. Im Browser die Zahl verpasster Takte beobachten. Sie sollte im Normalbetrieb nicht
   fortlaufend steigen. Auch das Nachsenden eines Rückstands testen.
7. Mindestens 24 Stunden auf dem tatsächlichen Gerät laufen lassen; freien
   Datenträgerspeicher, Temperaturen und Dienstprotokoll prüfen.

Die mitgelieferten Nachweise sind Softwareprüfungen. Ein physischer Pi 1 B war für
diese Erstellung nicht angeschlossen; eine gemessene Kapazitätsgarantie wird nicht behauptet.

## 10. Häufige Meldungen

| Meldung / Verhalten | Prüfung |
|---|---|
| WARTE AUF UHRZEIT | `timedatectl status`, NTP-Erreichbarkeit; alternativ Dauerbetrieb wählen |
| nicht eingerichtet | Serveradresse und individuellen Gerätezugang speichern |
| ELENA HTTP 401 | Gerätetoken prüfen; kein Benutzer-Login-Token verwenden |
| ELENA HTTP 403 | Geräte-ID muss zum Token passen |
| ELENA HTTP 422 | Systemzeit und Rohdaten-Aufbewahrungsfenster der Zentrale prüfen |
| ELENA HTTP 507 | Freien Speicher der Zentrale prüfen; Meldungen bleiben lokal gepuffert |
| Verbindung/TLS fehlgeschlagen | DNS, Netzwerk, Zertifikatsname und CA-Zertifikat prüfen |
| Einstellungen nicht änderbar | Den gewählten Aufzug zuerst beenden |
| Verworfen-Zähler steigt | Puffer ist voll oder lokaler Schreibfehler; Verbindung und Speicher prüfen |

Nach Übertragungsfehlern verwendet der Sender eine Wartezeit von 1 bis höchstens
60 Sekunden vor dem nächsten Versuch je Gerät. Die Simulation läuft dabei weiter.

## 10. Telemetrie V2 und Protokollbetrieb

Zuerst die ELENA-Webzentrale mit den V2-Serveränderungen bereitstellen. Der Endpunkt
bleibt POST /api/v1/ingest/telemetry. Der Pi prüft vor der ersten V2-Übertragung die
angemeldete GET-Abfrage /api/v1/ingest/capabilities. Ohne bestätigte V2-Unterstützung
bleiben Meldungen im Ausfallpuffer. Alte V1-Geräte und bereits gespeicherte
V1-Meldungen funktionieren am erweiterten Server weiterhin.

Neue Konfigurationen belegen Aufzug 1 direkt, Aufzug 2 über Modbus/TCP,
Aufzug 3 über BACnet/IP und Aufzug 4 über CANopen/SocketCAN. Die übrigen
Aufzüge verwenden direkte Telemetrie. Vorhandene V1-Konfigurationen werden
unter Erhalt der bisherigen direkten Übertragung eingelesen.

Der Installer richtet elena-vcan.service für vcan0 bis vcan15 ein. Fehlt die
vcan-Kernelunterstützung, bleiben die anderen Quellen verfügbar; die CAN-Quelle
meldet fehlende Daten. Prüfen:

```sh
systemctl status elena-vcan.service
ip -details link show vcan3
journalctl -u elena-simulator.service -n 100
```

Für einen realen Aufzug zuerst die Erfassung beenden. Unter Quelle und Protokoll
Reale Steuerung wählen, erreichbare IP/Port beziehungsweise SocketCAN-Interface,
Profilkennung und die zuvor geprüfte Datenpunktzuordnung eintragen. Das
Referenzprofil wird für reale Anlagen nicht automatisch verwendet. Erst mit
fertiger Zuordnung lässt sich die Konfiguration speichern.

Modbus/TCP benötigt eine erreichbare lesbare Schnittstelle. BACnet/IP unterstützt
hier lokale IPv4-Unicast-Verbindungen; BBMD, BACnet/SC und segmentierte Antworten
sind nicht implementiert. Die CAN-Anbindung benötigt einen passenden Linux-
SocketCAN-Adapter sowie elektrische Anpassung, Terminierung und vereinbarte
Busparameter. Ein nackter Pi-GPIO ist kein CAN-Anschluss. Für rein passives CAN-
Monitoring muss der CAN-Controller zusätzlich im Listen-only-Modus eingerichtet
werden; allein der passive Anwendungsmodus ersetzt diese Controller-Einstellung
nicht. Die Anwendung verändert weder Bitrate noch bestehende CAN-Schnittstellen.

Die Adapter führen keine Schreibbefehle an Steuerungen aus. SDO-Lesezugriffe
senden Anfragen; der passive PDO-Modus sendet keine Anwendungsframes. Start,
Pause und Beenden betreffen bei realen Quellen ausschließlich die Erfassung.
Ein Anschluss am realen Aufzug setzt eine abgestimmte und separat geprüfte
Schnittstellenkonfiguration voraus. Ein Simulatorlauf ersetzt diese Prüfung nicht.

## Sniffer und Service-WLAN ab 1.6.0

Der Menüpunkt **Sniffer** integriert den empfangenden Zweiport-Monitor für die
diDatatracker-Teststellung mit HEX/ASCII, Aufnahmen und CSV/TSV-Export.
**Service-AP** zeigt den USB-WLAN-Status. Einrichtung des RT3070-Access-Points,
Anschlüsse und Grenzen stehen in **[SNIFFER.md](SNIFFER.md)**.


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


### Weblogin verwalten (ab 1.6.3)

Menü **Login-Passwort**: aktuelles Passwort eingeben, neues Passwort mit 8–128
Zeichen zweimal eingeben und **Passwort setzen / ändern** wählen. Über
**Auf elena123 zurücksetzen** gilt anschließend wieder `admin` / `elena123`.
Das aktuelle Passwort ist für beide Aktionen erforderlich. Bereits verwendete
Zugangsdaten werden sofort ungültig; auf **Neu anmelden** klicken und die neuen
Zugangsdaten im Browser eingeben. Andere Browser müssen sich ebenfalls neu anmelden.
Simulation und Puffer laufen bei Änderungen über die Weboberfläche weiter.
Updates behalten vorhandene Passwörter grundsätzlich bei.

Bei vergessenem Passwort per SSH:

```sh
sudo -u elena-simulator python3 /opt/elena-simulator/app.py --reset-password
sudo systemctl restart elena-simulator
```

Dieser Neustart beginnt neue Simulationsläufe; gepufferte Meldungen bleiben erhalten.
WLAN-Passwort, Linux-/SSH-Passwort und Weblogin werden getrennt verwaltet.
