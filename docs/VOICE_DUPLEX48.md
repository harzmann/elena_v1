# Direkter Halb-/Vollduplex-Vergleich

Stand: 18.12.2026. Copyright (c) 2026 Joerg Harzmann.

## Messaufbau und Aussagegrenzen

Zentrale 0.11.27 und Fahrkorb 0.11.16 bleiben unveraendert. Lokale
SIP/RTP-Gegenstelle auf dem PC ueber Ethernet, beide ESP32 im selben
Betriebs-WLAN. Service-AP und Anzeige bleiben aktiviert. Dieselbe begrenzte
Web-Abfrage erfolgt alle zehn Sekunden. Reihenfolge: full, half, half, full,
jeweils zehn 30-Sekunden-Bloecke. PC-Sprechtaste wechselt alle 30 Sekunden;
im Vollduplex beeinflusst dies die Freigabe beider Sprachrichtungen nicht.
Vor jedem Fenster werden beide Geraete warm gestartet.

Die ersten zwei Sekunden jedes Blocks werden getrennt als Umschaltphase
erfasst. Die verbleibenden rund 28 Sekunden bilden das stabile Messfenster.
Leere Wiedergabeframes werden auf tatsaechlich aktivierte Wiedergabe
bezogen (played + empty). Absichtlich abgeschaltete Halbduplex-Richtungen
sind keine Wiedergabeluecken. Pufferverwerfungen sind keine zusaetzlichen,
unabhaengig addierbaren Netzverluste.

Die zentrale RTP-Unterlaufzaehlung bleibt ueber Medienepochen bestehen.
RTP-late und PC-Jitterzaehler koennen beim Epochenwechsel zurueckgesetzt
werden; Vergleiche dieser Zaehler verwenden nur Fenster ohne beobachteten
Epochenwechsel. Automatische Halbduplex-Rueckfaelle werden ausgewiesen,
nicht als erfolgreicher Vollduplex interpretiert.

Das Internet-/Standard-SIP-Profil fordert in mediaUpdate() unabhaengig von
der gespeicherten Praeferenz Vollduplex an. Ein blosses Setzen von half
waere dort kein echter Gegenversuch. Deshalb ist dies ein lokaler Vergleich
von WLAN und Geraeteverarbeitung, kein Halbduplex-Nachweis ueber Hetzner.
Die urspruengliche Cloud-Konfiguration wird abschliessend wiederhergestellt.
Es werden keine externen Notrufe, keine Soundkartenwiedergabe und keine
akustischen Aufnahmen ausgefuehrt.

## Umschaltung und Satzanfaenge

Die reale gemeinsame C++-Mediensteuerung und der Audiomischer wurden mit
markierten Anfangsframes und synthetischen Bestaetigungszeiten von 160,
200 und 300 ms geprueft: insgesamt zwoelf Szenarien in beiden Richtungen.
Im Halbduplex aendert der Richtungswechsel die Medienepoche. Bis zur
Bestaetigung bleibt der neue Sprachweg stumm; die Anfangsframes werden
nicht nachtraeglich wiedergegeben. Im Vollduplex aendert derselbe
Sprechtastenwechsel die Epoche nicht, alle markierten Anfangsframes bleiben
im digitalen Mischer erhalten. Dies ist ein Modelltest mit dem echten Code,
keine gemessene akustische Verzoegerung.

Die Fahrkorb-Firmware entleert bei Epochenwechsel die Audiowarteschlangen
und sperrt den Kontext fuer 160 ms, bevor sie bestaetigt. Hinzu kommen
Netz-/Steuerlaufzeiten. Sofortiges Sprechen beim Halbduplex-Umschalten kann
daher Satzanfaenge abschneiden. Der akustische End-to-End-Nachweis benoetigt
weiterhin die Positionierung des Headsets durch den Benutzer.

## Auffaelliger Vorlauf

Der erste streng pruefende Vorlauf duplex47 wurde nach rund 27 Sekunden
wegen eines automatischen Vollduplex-Rueckfalls beendet. Grundzaehler 8
bezeichnet die Medienverhandlung. Die Aufzeichnung wurde erhalten; die
Betriebskonfiguration wurde anschliessend unabhaengig per USB bestaetigt.
Die vollstaendige ABBA-Reihe duplex48 erfasst solche Rueckfaelle als
Messergebnis, statt sie durch einen sofortigen Abbruch auszublenden.

## Unterschiede der bestehenden Implementierung

Die AEC-Schleife in audio_duplex09.h verarbeitet bei gesundem AEC-Backend
auch im Halbduplex weiter. Die Funklast wird also reduziert, ohne dass
damit die gesamte AEC-Rechenarbeit entfaellt. Die Wiedergabe-Startreserve
betraegt im Vollduplex vier Frames, im Halbduplex null. Beide Modi wurden
mit ihrer unveraenderten vorhandenen Implementierung verglichen; diese
Unterschiede wurden nicht durch eine Testfirmware nivelliert.

Die zaehlbare Halbierung betrifft im Messprotokoll die Audio-SDK-Abgaben
der Zentrale an den Fahrkorb, gemittelt ueber abwechselnde Sprechrichtungen.
Eine SDK-Abgabe allein beweist keine Zustellung am Fahrkorb. Die SIP/RTP-
Gegenstelle sendet in beiden Modi weiterhin den 20-ms-RTP-Takt, bei gesperrter
Richtung mit Stille. Der LAN-/Internet-RTP-Verkehr halbiert sich daher
nicht automatisch zusammen mit dem lokalen Fahrkorb-Audioverkehr.


Nachtrag 18.12.2026: Bereinigter Halb-/Vollduplex-Vergleich abgeschlossen.
Ergebnisse und Grenzen: VOICE_DUPLEX50.md. Vorreihe 48 war beeintraechtigt.
