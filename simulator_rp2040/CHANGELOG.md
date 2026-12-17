# Änderungen

## 2026-12-15 - V1.6.0: Personenbetrieb und Richtungssammelsteuerung

- Betriebsart PERSONEN (3) mit getrenntem Personenmodell und Dispatcher ohne Zugriff auf private Fahrtziele. Außenrufe aufwärts/abwärts, zeitversetzte Kabinentasten, richtungsbezogene Quittierung und sichere Zwischenhalte.
- Statischer Pool mit 128 Personen, 8-Personen-/630-kg-Kabine, individuelle Gewichte und Durchgänge; Last aus tatsächlicher Belegung, Überlast-Rücktritt, keine Wiedereinstiegsschleife und keine verwaisten Rufe nach Einstieg bei offener Tür.
- Gemischt/Wohnhaus/Büro, Tagesverlauf Europe/Berlin mit Sommerzeit oder Dauerbetrieb, 30/120/360 Personen pro Stunde und dokumentierte Tages-/Wochenendfaktoren.
- LCD-Tastermenü und Windows-Konfiguration ergänzt, versioniertes CFG-Format 2 mit Leser für Version 1, I2C-Layout erhalten und Moduswert 3 dokumentiert. Keine Schemaänderung an der ELENA-Webzentrale oder Änderung des integrierten ESP32-Simulators.
- Personenlog P*.CSV mit 64-Bit-Laufkennung und Warte-/Beförderungszeiten; asynchrones Schreiben, gemeinsames Schließen/Rotieren und sichere USB-Übergabe; Auswertungswerkzeug ergänzt.
- Aktuelle Firmware-/Windows-Buildeinstiege um Pico und native PE-Ressourcen erweitert. Fertige BIN/UF2/EXE werden gegen aktuellen Quellstand geprüft; private Nachweise bleiben extern.
- Benutzerhandbuch mit Bedienung, sämtlichen Parametern, tatsächlichen Displaybildern und Hitachi-/Curtin-/ILE-Quellen ergänzt. Host- und Regressionsprüfungen; Hardwareabnahme mangels angeschlossenem Pico offen.

## 2026-12-13 - V1.5.0: WLAN und ELENA-Webzentrale

- Pico 2 W sendet simulierte Zustände direkt per WLAN/HTTPS an die ELENA-Webzentrale; Zugangsdaten werden separat konfiguriert.
- Persistente SD-Warteschlange mit Ereignisidentitäten und Wiederholung; Hosttests für Antwortparser, Konfiguration und unterbrochene Schreibvorgänge.
- Windows-Konfigurationsprogramm auf dem USB-SD-Datenträger mit Gerätezugangsimport und lesender Identitätsprüfung; ELENA-Icon und LCD-Startbild.
- Verdrahtung des Pico-2-W-LCD-Profils V1.4 bleibt gültig; Pico H bleibt ohne WLAN.
- Vollständiges V1.5-Lieferpaket erstellt, ohne private Gerätezugänge. Reale Funk-/TLS-/SD-/LCD-Abnahme weiterhin offen.

## 2026-12-12 - V1.4.0: SD-Kapazität, USB-Datenträger und RTCSync

- Pico 2 W: freier und gesamter FAT-Datenbereich in MiB, Karten-/Logstatus und Tool-Status auf der Diagnoseseite; Aktualisierung alle zehn Sekunden, eingefrorener Wert im PC-Modus mit CA markiert.
- TinyUSB CDC+MSC mit eigener, vom Pico-H-Ziel getrennter Konfiguration. Automatisches Beenden der Simulation und vollständiges Leeren/Synchronisieren/Schließen des Logs vor exklusiver SD-Übergabe. Kein Firmware-Remount nach Auswerfen, Suspend oder USB-Reset bis zum Neustart.
- Aufzug-RTCSync.exe als Flash-Payload; auf SD installieren, identischen Inhalt erhalten, abweichende Version mit .new/.bak-Wiederherstellung ersetzen. Windows-Helfer synchronisiert DS3231-UTC automatisch beim Erkennen und alle 60 Sekunden, solange das Fenster geöffnet bleibt.
- Geräteerkennung, Zeitprotokoll und Selbsttests aus Tiny DLTNG adaptiert; SD-Installation und MSC-Übergabe an dessen Prinzip angelehnt. Quellenherkunft mit Hashes dokumentiert; Originalprojekt unverändert.
- Nonce-/Versionsprüfung, Fünf-Sekunden-Ablauf, strenge Datumskontrolle und RTC-Schreib-/Rückleseprüfung; SDINFO über CDC, I2C-Diagnosebit 7 für PC-Modus.
- Hostprüfungen mit tatsächlichem FatFs, Speicherdienst und MSC-Callbacks auf RAM-Karte: normale/volle/fehlende/unformatierte Karte, Teilsektoren, Bereichsgrenzen, Auswerfen, I/O-Fehler, Installation, Austausch und Wiederherstellung bestanden. C#-Selbsttest, Modell-/Display-/RTC-Tests und beide MCU-Builds bestanden; physische Hardwareabnahme offen.

## 2026-12-12 - V1.3.0: Pico 2 W und Waveshare Pico-LCD-1.3

- Eigenes Pico-2-W-/RP2350-Buildziel mit offizieller SDK/picotool-UF2 und 4-MB-Boardprofil.
- ST7789-Farbanzeige 240 x 240, statischer RGB565-Puffer und asynchrone SPI-TX-DMA; schwarzer 1-Pixel-Rand.
- LCD-Taster A/B/X/Y und Joystick integriert; bestehende Simulations-/Menüfunktionen übernommen.
- SD auf GP4/5/6/7, DS3231 auf I2C0 GP0/1, externer I2C-Slave auf I2C1 GP26/27: keine Konflikte mit LCD und Tastern.
- FAT-Zeitstempeladapter ohne RP2040-Kalender-RTC; keine GP25-LED-Ansteuerung am W-Board.
- Pico-2-W- und Pico-H-Firmware gebaut; Hosttests für Modell, RTC/FAT, Datenformat und LCD-Ränder/Tür/Last bestanden. Physische Hardwareabnahme offen.

## 2026-12-12 - V1.2.0: Tastermenü und Simulationsläufe

- Menü startet gestoppt: KEY0 wählt, KEY1 bestätigt STARTEN oder BEENDEN.
- Pause/Weiter, Betriebsart, Anzeigeseiten und sichere SD-Freigabe im selben Menü.
- Beenden setzt den virtuellen Aufzug ins EG zurück; neue Läufe behalten den Modus und die fortlaufende Ereignissequenz.
- USB START/STOP ergänzt; I2C- und Log-Diagnosebit 6 kennzeichnet gestoppte Simulation.
- Schwarzer 1-Pixel-Rand auch im Menü; Bildpuffer wird ohne zweiten 1-KiB-Stackpuffer eingerückt.
- Je Kern 4 KiB Stack für Display-/USB- bzw. FatFs-Aufrufketten reserviert.
- Firmwarebuild und Hostprüfungen für Menü, Laufgrenzen, Datenstatus und schwarze Ränder bestanden. Physische Taster-/OLED-Prüfung bleibt offen.

## 2026-12-12 - V1.1.1: Schwarzer Displayrand

- Auf allen drei Displayseiten umlaufend exakt ein Pixel schwarz; Inhalt in einer 62 x 126 Pixel großen Innenfläche.
- Schacht, Fahrkorb und untere Textzeilen eingerückt, damit keine Schrift oder Grafik am Rand abgeschnitten wird.
- Firmwarebuild und Hostprüfungen einschließlich aller Displayränder bestanden; physische Hardwareprüfung weiterhin offen.

## 2026-12-12 - V1.1.0: Hochformat mit Tür- und Lastanzeige

- Alle OLED-Seiten auf 64 x 128 Pixel im Hochformat umgestellt; 90-Grad-Drehung im SPI-Transport.
- Schacht in der Fahransicht über die vollen 128 Pixel Höhe, mit fünf Etagenmarkierungen und beweglichem Fahrkorb.
- Zwei Türbalken öffnen von der Mitte zu den Seiten. Ein unabhängiger Lastbalken füllt den unteren Fahrkorbbereich.
- Überlast wird durch einen vollen Lastbalken, ein Ausrufezeichen am Korb und den tatsächlichen Prozentwert angezeigt.
- Diagnose im Hochformat: SD AKTIV, SD FREI, SD FEHLER und ZEITFEHLER.
- Vergleichsbilder und eine aus dem tatsächlichen Simulationslauf erzeugte Displayanimation ergänzt; Handbuch aktualisiert.
- RP2040-Build sowie Hostprüfungen für Rotation, Schachtgrenzen, Tür-/Lastdarstellung und bestehende Fahr-/Fehlerabläufe bestanden. Reale OLED-Ausrichtung und Hardwareabnahme weiterhin offen.

## 2026-12-12 - V1.0.0: Erste Lieferung

- Autonomer Simulator für fünf Haltestellen mit SH1107, RTC, SD und vorbereitetem I2C-Slave.
- Normalbetrieb, Demo und manuelle Bedienung; neun Fehlerprofile und 20 Zustände.
- Firmwarebuild, 24 simulierte Stunden Normalbetrieb, 40 Minuten Demo und RTC-Mocktests bestanden; physische Abnahme offen.
