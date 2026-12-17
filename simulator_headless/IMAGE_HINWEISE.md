# Privates Pi-1-Image

Copyright © 2026 Jörg Harzmann.

Das Image enthält Raspberry Pi OS Lite 32-bit, die fertig gebaute ARMv6-Anwendung,
DHCP, NTP, SSH, Webbedienung und 16 getrennte Zugänge für das eigene ELENA-Labor.
Die Zugangsdaten liegen separat beim privaten Image. Es ist für einen gleichzeitig
betriebenen Pi vorgesehen.

Die Datei mit Endung .img.xz im Raspberry Pi Imager als eigenes Image auswählen
und auf eine SD-Karte mit mindestens 8 GB schreiben. Dabei wird die Karte gelöscht.
Zusätzliche Betriebssystem-Anpassungen im Imager überspringen, damit die bereits
vorbereiteten Zugangseinstellungen gelten. Die Karte in den Raspberry Pi 1 B
stecken, Ethernet anschließen und einschalten. Das System erzeugt eigene SSH-
Hostschlüssel und erweitert die Rootpartition bei Bedarf auf die Kartengröße.
Dabei sind automatische Neustarts möglich; für den ersten Start einige Minuten
warten. Die Weboberfläche ist unter http://elena-lab.local:8080 oder der vom Router
vergebenen IP-Adresse auf Port 8080 erreichbar.

Webbenutzer ist admin; SSH-Benutzer ist elena. Die beiden individuellen Passwörter
stehen in der privaten Zugangsdaten-Datei. Anwendung und Betriebssystem sind
vorbereitet; beim ersten Start ist kein Kompilieren oder Installieren nötig.

Die Konfiguration verwendet Dauerbetrieb, Gemischt, Normal, Autostart und fünf
Sekunden regelmäßiges Meldeintervall; Zustandsänderungen werden zusätzlich
übertragen. Aufzug 1 nutzt ELENA direkt, Aufzug 2 Modbus/TCP, Aufzug 3 BACnet/IP,
Aufzug 4 CANopen-Lift, Aufzug 5–16 ELENA direkt. Die drei Protokollemulatoren
werden lokal betrieben. Änderungen sind in der Weboberfläche möglich.

Das Image enthält individuelle Gerätetoken und ist vertraulich aufzubewahren.
Die allgemeinen Installations-ZIP-Pakete enthalten diese Zugangsdaten nicht.
Eine Software- oder Emulationsprüfung ersetzt keine Abnahme auf dem eigenen
Pi 1 B, der konkreten SD-Karte und einer realen Aufzugssteuerung.

## Service-WLAN ab Image 1.6.1

LM816 oder RT3070 anstecken. Treiber und Firmware sind vorbereitet; das WLAN
ELENA-Service wird mit einem der beiden Sticks automatisch gestartet.
SSID/individuelles WLAN-Passwort stehen in der privaten Zugangsdaten-Datei.
Android/Notebook mit diesem WLAN verbinden und http://192.168.77.1:8080 öffnen.
Bei „WLAN ohne Internet“ verbunden bleiben. Anleitung und technische Grenzen:
[SNIFFER.md](SNIFFER.md). Ein neuer Kernel benötigt einen passend geprüften LM816-Treiber.
