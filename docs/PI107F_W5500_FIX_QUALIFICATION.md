# Pi107f: W5500-Zeitlimit korrigiert, Dauerlauf und Wiederanlauf bestanden

Copyright (c) 2026 Joerg Harzmann.

## Ergebnis

Der gezielt nachgestellte SDK-Zeitlimitfehler ist mit dem korrigierten W5500-Treiber behoben: SEND_OK wurde auch nach2025us Pruefverzoegerung korrekt akzeptiert. Der anschliessende natuerliche4MHz-Hauptlauf mit24x300s=7200s/360000Referenzframes, der540-s-Einzelruf und der300-s-Nachlauf nach echten Pi-/Mini-Neustarts blieben ohne Sendefehler, Audiofehlframes oder RTP-Verluste. Alle vierP100-Kontrollrufe bestanden im ersten Versuch. Es gab keine ungeplante Neuanmeldung; der physische Ausloeser des alten seltenen Pi107d-Ereignisses bleibt mangels erneuten Auftretens offen.

## Was konkret geaendert wurde

Das separate Ziel `fahrkorb_s3_w5500_fix109`, Version `0.13.5-w5500-fix109`, verwendet eine aus dem installierten IDF5.5.5 gebaute W5500-MAC-Quelldatei mit eigenem Konstruktor. Der globale SDK-Cache und die bisherigen qualifizierten Firmwareziele wurden nicht ersetzt. Espressif-Copyright/SPDX und Apache-2.0-Lizenz sind erhalten; ELENA-Aenderungen sind gekennzeichnet. Buildkennung: `831b5282a90042ccdf6b3b8304cd3b0074b9add1e848490221c73a79df33e4ee`.

- Nach SEND wird die Abschlussbestaetigung vor einer allein zeitbedingten Fehlerrueckgabe ausgewertet. Das Zeitbudget bleibt200us bei100Mbit/s und1500us bei10Mbit/s.
- Echte PHY-/SPI-Fehler, fehlende Bestaetigung nach dem Budget und Fehler beim Loeschen der Bestaetigung bleiben Fehler.
- Ein vorher unbestaetigter SEND wird vor dem Einstellen eines neuen Frames abgearbeitet. Alte SEND_OK-Bits werden bereinigt; eine alte Bestaetigung darf nicht das naechste Paket bestaetigen. Keine blinde Wiederholung mehrdeutig bereits versendeter Pakete.
- Der Audio-Codec, UDP-/Authentifizierungs-/Sequenzlogik, Quellprioritaet5 und Audiopuffer bleiben unveraendert. Keine zusaetzliche Audioreserve als Fehlerumgehung.
- Diagnoseereignisse haben64-Bit-Mikrosekunden. Neben dem128-Ereignisring bleiben die ersten24Fehlerereignisse nach Betriebsbereitschaft unabhaengig vom Ringueberlauf erhalten. Bereitschaftswechsel enthalten Link/IP/Netif sowie Initialisierungs- und Konfigurationsgueltigkeit. Auffaellige PHY-Werte werden mit drei Wiederholungslesungen sowie Chip-/Socketstatus erfasst.

Relevante Quellen: [W5500-MAC](../firmware/src/w5500_109/esp_eth_mac_w5500.c), [gemeinsame Abschlusslogik](../firmware/include/w5500_tx_wait109.h), [Diagnose und Selbsttests](../firmware/src/w5500_probe109.cpp), [Mini-Station](../firmware/src/mini_station107f.cpp). Die genaue Testkonfiguration steht im [Pruefplan](PI107F_TESTPLAN.md).

## Aufbau und Pruefwerte

Gleicher Ersatz-Mini/W5500 wie Pi107d2b: ESP32-S3FH4R2,4MiB Flash/2MiB PSRAM. USR-ES1 ueber SPI4MHz,100Mbit/s Vollduplex, Polling10ms ohne INT. PinsSCK4/MOSI5/MISO6/CS7/RESET8 gemaess Steckplan A. Mini -> Ethernet -> unveraenderter Pi107 -> LAN/Internet -> Hetzner-Pilotzentrale. PCMA64 durchgaengig, Protokoll4, Vollduplex, Reserven21/17/22. WLAN am Mini und Pi aus. RTC/SD werden in diesem isolierten Mini-Test nicht angesteuert.

| Phase | Referenzzeit | Referenzframes | SDK-Sendefehler | Audiofehlframes Pi / Mini | Verpasste Quellframes | Externe RTP-Verluste |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hauptlauf | 7200 s | 360000 | 0 | 0 / 0 | 0 | 0 |
| Langer Einzelruf | 540 s | 27000 | 0 | 0 / 0 | 0 | 0 |
| Nach echten Neustarts | 300 s | 15000 | 0 | 0 / 0 | 0 | 0 |
| Vorlauf | 30 s | 1500 | 0 | 0 / 0 | 0 | 0 |
| Kontrollierte Zeitlimitregression | 30 s | 1500 | 0 | 0 / 0 | 0 | 0 |

Der Hauptlauf besteht wie Pi107d2b aus24getrennten300-s-Rufen und ist kein einzelner Zweistundenruf. Zaehlerdifferenzen erfassen die archivierten Messfenster einschliesslich weniger Sekunden Randzeit; Referenzsequenzen haben die angegebene Nettodauer und alle fortlaufende Quellindizes. Die kontrollierte Regressionspause ist getrennt von den natuerlichen Dauerlaufwerten.

In allen Phasen:0verspaetete/uebergelaufene Audioframes,0Mic-Leerlaeufe,0Mini-Wiedergabeleerlaeufe,0PLC-/Stummschaltframes und0zusaetzliche Zeitachsen-Nachfuehrung. Beide echten Wiederanlaeufe durch neue Pi-OS-Bootkennung beziehungsweise zurueckgesetzte MCU-Laufzeit mit erneuter Bereitschaft belegt. P100 vor/nach Hauptlauf, nach Neustarts und abschliessend jeweils erster Versuch.

## Gezielt nachgewiesene Zeitlimitkorrektur

Die neun bei jedem Mini-Start ausgefuehrten Pruefungen verwenden dieselbe Abschlussfunktion wie der Treiber: normale Bestaetigung, Bestaetigung nach dem Budget, echter Timeout ohne Bestaetigung, spaetere Bestaetigung eines vorher unklaren Abschlusses, fehlender PHY-Link trotz ACK, PHY-Lesefehler, IRQ-Lesefehler, ACK-Loeschfehler und Zeitbasis oberhalb32Bit. Neun erfolgreiche Pruefungen sind vor der Rufbereitschaft gefordert. Die Tests simulieren Registerantworten; der zusaetzliche reale Regressionsruf prueft den Hardwarepfad.

Vor dem Hauptlauf wurde genau ein AUDIO-Sendevorgang nach SEND um zweiRTOS-Ticks angehalten. Transport-Boot76804498, Sequenz1333:2025us Abschlusszeit, PHY0xff, Sn_IR0x10/SEND_OK,0SPI-Fehler, SDK-RueckgabeESP_OK. Genau dieses Datagramm wurde einmal im Pi-Kernel aufeth0 nachgewiesen. Keine Audiofehlframes oder Sendefehler daraus. Im alten Pi107e-Gegenversuch fuehrte eine entsprechende einmalige Pause bei986us noch zuESP_FAIL/errno-1 trotz zugestelltem Paket. Das belegt die Korrektur des untersuchten Fehlermodus; es ist keine akustische oder Ende-zu-Ende-Latenzmessung.

Ueber die gesamte Diagnose wurden5295Bestaetigungen nach mehr als200us beobachtet, davon eine absichtlich verzoegert. Diese Zahl umfasst auch Nicht-AUDIO-Verkehr und Zeit fuer Registerzugriffe. Sie ist weder die Zahl frueher verlorener Pakete noch gleichbedeutend mit ebenso vielen vermiedenen alten SDK-Fehlerrueckgaben.

## Mitschnitte, Ressourcen und Sprachverzoegerung

Alle Messfenster:0fehlende lokale UDP-Sequenzen am Pi,0lokale Rueckwaertsschritte/Duplikate und0RTP-Sequenzluecken/Duplikate am privaten Protokoll-Relay vor Asterisk. Alle drei Mitschnittbeobachter melden0Aufzeichnungsverluste. Im Hauptlauf groesste lokale AUDIO-Ankunftspause Mini->Pi 72.4ms, Pi->Mini 32.0ms. Vor Asterisk groesste RTP-Ankunftspause in Richtung Geraet 40.3ms, vom Geraet 143.9ms; die unveraenderten Reserven ueberbrueckten diese Pausen im Softwaretest.

Keine zusaetzlichen Audiopuffer. Nominale Reserven wie im Vergleichsstand: abwaerts720ms, aufwaerts420ms. Hauptlauf: gemittelte beobachtete Queue-Verweilzeit am Pi-RTP-Puffer 408.2ms und im Mini-Wiedergabepuffer 323.4ms; das sind einzelne Pufferbeobachtungen und keine akustische Gesamtlatenz. Keine zusaetzliche Zeitachsenverschiebung. Die SSH-Clock-Beobachtungen wurden am Ende wiederholt, ohne Uhren zu verstellen; Drift und Randunsicherheit stehen getrennt in den Mitschnitt-Zusammenfassungen.

Linux-UDP:0InErrors/RcvbufErrors/SndbufErrors/MemErrors. Ein erwarteter SSH-Beobachtungsfehler waehrend des geplanten Pi-Neustarts, keiner ausserhalb. Der generische eth0-RX-Dropzaehler erhoehte sich im gesamten Ressourcenintervall um132; daraus ist kein bestimmter Sprachfluss ableitbar. Die beobachteten Sprachsequenzen weisen keine Luecken auf. Keine Behauptung, dass beliebiger sonstiger LAN-Verkehr verlustfrei gewesen sei.

## Neuanmeldung und verbleibende Grenze

5317Diagnoseereignisse aus zwei MCU-Startphasen abgeholt; ihre Ereignisnummern sind jeweils vom ersten bis zum letzten beobachteten Ereignis lueckenlos. Der64-Bit-Zeitstempel wurde auch oberhalb des alten32-Bit-Mikrosekundenbereichs tatsaechlich benutzt. Kein echter MAC-TX-/SPI-Fehler, kein ueberlappender Sendeaufruf, kein negativer Bereitschaftswechsel und keine erste Fehlerlatche. Die PHY-Linkabfragen ohne Link waehrend der Initialisierung liegen vor der Betriebsbereitschaft und sind keine laufenden Verbindungsabbrueche.

Nur die geplanten Pi-/Mini-Neustarts verursachten die erwarteten Wiederanmeldungen. Eine ungeplante Neuanmeldung wie im alten Pi107d-Einzelfall trat nicht auf. Deshalb gibt es keinen neuen Beweis, ob damals PHY/Kabel/Switch, Versorgung/Reset oder ein falscher SPI-Lesewert den ersten Bereitschaftsverlust ausloeste. Diese alte physische Ursache ist weiterhin offen. Die erweiterte Diagnose ist fuer einen weiteren instrumentierten Nachstellversuch vorbereitet; nach der Ruecksicherung ist sie nicht mehr aktiv. Authentifizierung, Sequenzpruefung und sicherheitsgerichtete Bereitschaftsruecksetzung wurden nicht abgeschwaecht.

Der Mini besitzt keine Audiohardware/AEC. Das Ergebnis gilt fuer den beschriebenen synthetischen Sprach-, Netzwerk- und Software-Wiedergabetest. Eine akustische Qualitaets-/AEC-Abnahme oder komplette Serienfreigabe folgt daraus nicht.

## Ruecksicherung und Belege

Offizieller Build, Herkunfts-/Quellpruefung, Beleg aller drei fertigen BINs und Ruecklesen der geflashten Dateien abgeschlossen. Aktueller Firmware-Quellbestand stimmt mit dem getesteten eingefrorenen Build ueberein. Nach dem Test Original-Mini vollstaendig4MiB wiederhergestellt/rueckgelesen und alle drei Original-BINs erneut geprueft. Mini wie vor dem Test im Download-ROM. Alle112Pi-Anwendungsdateien und die urspruengliche Pi-Konfiguration geprueft; WLAN aus. Pilot:0Sessions/0Kanaele/0Bench-Rufe. Eigene Gegenstelle und beide Pi-Mitschnittprozesse tatsaechlich beendet; Server-Mitschnitt beendet.

Maschinenbelege: [Phasen](../tmp/service_web23/pi107f/summary.json), [lokale UDP-Analyse](../tmp/service_web23/pi107f/header-summary.json), [RTP vor Asterisk](../tmp/service_web23/pi107f/server-raw-rtp-summary.json), [Treiber-/Neuanmeldediagnose](../tmp/service_web23/pi107f/driver-summary.json), [Endzustand](../tmp/service_web23/pi107f/final-system-proof.json). Private Originale und Herkunfts-/Buildbelege bleiben ausserhalb des Repositorys. Fruehere Pi107d2b/Pi107e-Ergebnisse bleiben unveraendert und werden nicht mit diesem Lauf zusammengerechnet.
