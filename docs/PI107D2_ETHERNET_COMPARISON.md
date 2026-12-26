# Pi107d2b: Mini mit W5500, korrigierter SPI-Takt im Ethernet-Vergleich

Copyright (c) 2026 Joerg Harzmann.

Pruefablauf abgeschlossen. Mini -> W5500/LAN -> unveraenderter Pi107 -> LAN/Internet -> Hetzner. WLAN am Mini und Pi aus; kein Service-AP. W5500: 100 Mbit/s Vollduplex, SPI 4 MHz, Polling ohne INT. SCK4/MOSI5/MISO6/CS7/RESET8 entsprechend Steckplan A. RTC/SD/OLED werden in diesem isolierten Sprach-Netzwerkvergleich nicht angesteuert.

Dieser korrigierte Lauf folgt auf den abgebrochenen ersten Pi107d-Versuch mit SPI1MHz:47Quelltaktluecken in1800s,0UDP-/RTP-Sequenzverluste. Der Abbruch und die Diagnose sind separat erhalten: [erster Versuch](PI107D_ETHERNET_COMPARISON.md).

Alle Laeufe PCMA64/Protokoll4/Vollduplex mit Reserven21/17/22Frames. Pi107d2b:24x300s Referenzsprache,30s Vorlauf,540s Einzelruf, echte Pi-OS-/Mini-Neustarts und300s Nachlauf.

| Messung im Hauptlauf | Pi107b Waveshare WLAN | Pi107c Mini WLAN | Pi107d2b Mini Ethernet |
|---|---:|---:|---:|
| Referenzdauer | 7200 s | 7200 s | 7200 s |
| Externe RTP-Verluste / zu spaet / Ueberlauf | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Fehlende AUDIO-Datagramme im Pi-Mitschnitt | 6 | 15 | 0 |
| Fehlende lokale Zeittakte am Pi | 11 | 28 | 0 |
| Verspaetete lokale Frames am Pi | 4 | 5 | 0 |
| Fehlende Wiedergabeframes Fahrkorb/Mini | 2 | 0 | 0 |
| Zusaetzliche Zeitachsen-Nachfuehrung | 0 ms | 160 ms | 0 ms |
| Sendeversuche mit SDK-Fehlerrueckgabe | 0 | 20 | 1 |
| Als abgewiesen gezaehlte AUDIO-Sendungen laut SDK | 0 | 0 | 1 |
| Groesste lokale AUDIO-Ankunftspause | 488.9 ms | 586.9 ms | 55.0 ms |

Rohmitschnitt-Luecken innerhalb der Messfenster und Audio-Zeittaktzaehler haben unterschiedliche Beobachtungsgrenzen. Bei Pi107b kommt ein AUDIO-Randereignis ausserhalb der Fenster hinzu. PLC ersetzt fehlende Samples; sie stellt keine verlorene Originalsprache wieder her. Nominale erste Pufferwartezeit unveraendert abwaerts720ms, aufwaerts420ms; angezeigte Zeitachsen-Nachfuehrung zusaetzlich und getrennt. Keine akustische Ende-zu-Ende-Latenzmessung.

P100: 4/4 erfolgreich; Versuche [1, 1, 1, 1]. Beide geplanten Wiederanlaeufe belegt. Zusatzphasen und Ressourcen stehen vollstaendig in summary.json. Alle drei Mitschnittbeobachter melden0Aufzeichnungsverluste. Generische NIC-Dropzaehler sind keinem Sprachfluss eindeutig zugeordnet.

Der Mini hat keine echte Audiohardware oder AEC. Sein Software-Wiedergabepuffer ist mit Pi107c vergleichbar; die akustische Qualitaet und die Eignung einer ESP32-Zentrale sind damit nicht freigegeben. Der Weg ist bei Pi107d2b weiterhin ueber den Pi, keine direkte SIP-Verbindung Mini-Hetzner. Verbleibende Luecken lassen sich aus einem Pi-Eingangsmitschnitt allein nicht abschliessend ESP-SPI-Treiber, Kabel/Switch oder Pi-Kernel zuweisen.

Endzustand: Frisch gesicherter Original-Mini-Flash vollstaendig wiederhergestellt/rueckgelesen, alle drei Original-BINs gegen ihren Quellstand geprueft; Mini im Download-Modus. Pi-Anwendung und urspruengliche Konfiguration geprueft. Waveshare war waehrend Pi107d2b nicht angeschlossen; kein behaupteter akustischer Abschluss- oder Waveshare-P100-Test. Eigene Testgegenstelle und Paketbeobachter beendet.

[Vergleichsdaten](../tmp/service_web23/pi107d2b/comparison-pi107b-pi107c.json), [Phasen](../tmp/service_web23/pi107d2b/summary.json), [lokale Paketklassifikation](../tmp/service_web23/pi107d2b/header-summary.json), [RTP-Mitschnitt](../tmp/service_web23/pi107d2b/server-raw-rtp-summary.json), [Wiederherstellung](../tmp/service_web23/pi107d2b/hardware-result.json).


## Abschliessende Einordnung und vorherige Versuche

Pi107d2 ist als vollstaendiger Neulauf internPi107d2b abgeschlossen:7200s=24x300s/360000Referenzframes, dazu540s Einzelruf und300s nach echten Pi-OS-/Mini-Neustarts. Alle Referenzsequenzen vollstaendig; alle vierP100-Kontrollrufe im ersten Versuch. Hauptlauf sowie beide Zusatzphasen:0Quelltaktluecken,0fehlende/verspaetete lokale Zeittakte amPi,0Mini-Software-Wiedergabefehler,0RTP-Verluste/zu spaet/Ueberlauf. Keine zusaetzliche Zeitachsen-Nachfuehrung und keine vergroesserten Puffer.

**SDK-Rueckmeldung getrennt von Zustellung:** Im Hauptlauf wurde1AUDIO-Sendung mit errno-1 als abgewiesen gezaehlt. Alle732Sequenznummern30387..31118 des eindeutig eingegrenzten Fehlerintervalls sind im Pi-Kernel-Mitschnitt vorhanden. Bei0Mitschnittverlusten und0Sequenzluecken liegt damit kein verlorenes Datagramm dieses Intervalls vor. Die1bleibt als SDK-Fehlerrueckmeldung dokumentiert; die genaue W5500-/Treiber-Sendebestaetigung ist nicht instrumentiert. Kein Anlass, Integritaets-/Sequenzpruefungen abzusenken. [Zustellbeleg](../tmp/service_web23/pi107d2b/sdk-failure-delivery-proof.json).

**Vorheriger80-Minuten-Versuch:** Der vorangegangenePi107d2-Lauf endete nach16vollstaendigen Fenstern durch eine Windows-Dateisperre im Messskript. Er bleibt separat:0Quelltakt-/Pi-Uplink-Luecken/0RTP-Verluste, aber1Mini-Software-Wiedergabefehler mit einer Integritaetsablehnung im selben Fenster; eine eindeutige Paketzuordnung ist nicht belegt. Der lokale Beobachter wurde durch koordinierten Lese-/Schreibmutex und begrenzte Wiederholungen korrigiert,100Generationen im parallelen Prozesstest bestanden. Danach wurde der kompletteZweistundenlauf neu begonnen; keine Mischung der80Minuten mit dem Neulauf. Die einzelne fruehere Luecke ist nicht aus der Gesamtbewertung entfernt. [Teilbefund](../tmp/service_web23/pi107d2/partial-summary.json).

**Frueherer Gespraechsabbruch bei1MHz:** Lokal eingegrenzt:2,813s Sendepause,46fehlende lokale Sequenzen und46Sendefehler. Anschliessend HELLO mit neuer Transport-Bootkennung trotz durchgehender MCU-Laufzeit. Der Pi setzte die Peerbereitschaft zurueck; das Gespraech endete rund279ms danach. Der unmittelbare Abbruchpfad liegt damit an der lokalen Wiederanmeldung. Der genaue W5500-Link-/IP-/SPI-/elektrische Ausloeser der kurzen Netzwerk-Neuinitialisierung bleibt offen. Im vollstaendigen4MHz-Hauptlauf inklusive der Zwischenzeiten0erneute lokale Handshakes und0Hetzner-Verbindungswiederherstellungen, kein Gespraechsabbruch. Anmelde-/Authentifizierungs-/Sicherheitsregeln bleiben unveraendert. [Ursache und Zeitfolge](../tmp/service_web23/pi107d/call-abort-diagnosis.json).

**Grenzen und Zustand:** Dieser Vergleich betrifft Netzwerk und Software-Audio auf dem Mini, keine akustische/AEC-/ADC-/DAC-Abnahme und keine Freigabe einer ESP32-Zentrale. Alle drei Varianten verwenden den Pi als Zentrale. Original-Mini4MiB vollstaendig zurueckgeschrieben und rueckgelesen, alle dreiOriginal-BINs geprueft, Mini im Download-Modus; unveraendertePi-Anwendung112Dateien und Originalkonfiguration geprueft. LAN aktiv, WLAN/AP aus. Pilot ohne offeneGespraeche; eigener Testpeerprozess tatsaechlich beendet. [Abschliessender Systembeleg](../tmp/service_web23/pi107d2b/final-system-proof.json).

Die118generischenNIC-rx_dropped-Inkremente stammen aus der gesamten Beobachtungszeit. Die abgetasteten Differenzen innerhalb der24Hauptlauf-Fenster ergeben 0; sie sind keinem Sprachfluss eindeutig zugeordnet. Linux-UDP-Fehler0, Mitschnittverluste aller dreiBeobachter0. [Fensterbezogene NIC-Zaehler](../tmp/service_web23/pi107d2b/sampled-nic-windows.json).
