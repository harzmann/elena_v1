# Pi107d: Ethernet-Test und Untersuchung der Quelltakte

Copyright (c) 2026 Joerg Harzmann.

24.12.2026. **Erster Pi107d-Versuch abgebrochen, nicht als bestandener Zweistundenlauf freigegeben.** Sechs vollstaendige300-s-Fenster (1800s) plus30s Vorlauf liegen vor. Der siebte Ruf endete unerwartet; die Schutzpruefung stoppte die Messung. Geplante Pi-/Mini-Wiederanlauftests wurden nicht erreicht. Mini-Originalflash vollstaendig wiederhergestellt/rueckgelesen, Pi112Dateien und Originalkonfiguration geprueft. Eigene Gegenstelle und beide Paketbeobachter beendet. Keine offenen Pilotgespraeche.

Aufbau: Ersatz-Mini -> W5500/LAN -> unveraenderter Pi107 -> LAN/Internet -> Hetzner. WLAN/AP aus. PCMA64/Protokoll4/Vollduplex, Reserven21/17/22Frames unveraendert. W5500SPI1MHz, Polling10ms, Link100Mbit/s Vollduplex. SCK4/MOSI5/MISO6/CS7/RESET8/INT offen entsprechend SteckplanA. Keine physische Audiohardware/AEC; Wiedergabe nurSoftware.

Vergleich der jeweils ersten sechs vollstaendigen5-Minuten-Fenster:

| Messung /1800s | Pi107b Waveshare WLAN | Pi107c Mini WLAN | Pi107d Mini Ethernet |
|---|---:|---:|---:|
| Externe RTP-Verluste | 0 | 0 | 0 |
| Fehlende Audio-Zeittakte amPi | 6 | 4 | 47 |
| Verspaetete lokale Frames amPi | 4 | 0 | 0 |
| Fehlende Wiedergabeframes Fahrkorb/Mini | 1 | 0 | 0 |
| Verpasste synthetische Quelltakte | nicht anwendbar | 0 | 47 |

**Lokalisierung:** In Pi107d0fehlende lokale UDP-Sequenznummern in beiden Richtungen,0RTP-Sequenzluecken vorAsterisk,0Mitschnittverluste beider Beobachter. Kein lokaler Verspaetungs-/Ueberlaufzaehler und keine zusaetzliche Zeitachsen-Nachfuehrung. Die47fehlenden Audio-Zeittakte passen in jedem der sechs Fenster exakt zu den47amMini ausgelassenen Quelltakten. Damit sind diese Luecken der synthetischen Erzeugung vor dem Versand zugeordnet; sie sind keine47Ethernet-Paketverluste. Groesste lokale AUDIO-Ankunftspause85,47ms, Gegenrichtung33,07ms. Wiedergabe-/PLC-Arbeit amMini maximal223us; dies erklaert die bis80ms langen Taktaussetzer nicht.

Vollstaendige7200-s-Vergleiche Pi107b/Pi107c: fehlende lokale Zeittakte11/28, verspaetete Frames4/5, Fahrkorb-/Software-Wiedergabefehler2/0, externeRTP-Verluste0/0. Diese Zweistundenwerte sind nicht mit der Pi107d-Teilmenge gleichzusetzen. Der fehlgeschlagene Ruf wird separat erhalten und nicht in erfolgreiche Messfenster umetikettiert.

**Offene Punkte:** Ursache des unerwarteten Gespraechsendes noch nicht abschliessend nachgewiesen. Zuletzt blieb Mini-Link/Ethernet aktiv, der Pi meldete call_failed und verlor den Operator-/Medienstatus. Die zusaetzlichen PLC-/Nullframes in diesem abgebrochenen Ruf sind kein regulaeres Hauptlaufergebnis. Kein Nachweis bestandener Wiederanlaeufe oder akustischer Qualitaet.

**Anschliessende Untersuchung:** Getrennter DiagnoseversuchPi107dx mit internem64-Ereignisring fuer Aufwachverspaetung/vorherige Rechenarbeit/Schlafdauer, Quelltask- und Netzwerkschleifen-Maximalzeiten. KontrollierteSPI-Folge1/4/8/1/4MHz, je300s gleicheReferenzsprache, alle Aenderungen/Neustarts nur im Leerlauf. Identische Codec-/Puffer-/Protokollparameter; synthetischer Generator wird nicht durch nachtraegliche Burst-Ausgabe kaschiert. Ergebnisse werden ergaenzt. Zusaetzlich nur transaktionsbezogene SIP-Metadaten des eigenen Pilot-Slots, keine SIP-Inhalte/Authentifizierungsheader.

[Teilzusammenfassung](../tmp/service_web23/pi107d/partial-summary.json), [gleiche30-Minuten-Fenster](../tmp/service_web23/pi107d/comparison-first30min.json), [lokale Paketklassifikation](../tmp/service_web23/pi107d/header-summary.json), [RTP vorAsterisk](../tmp/service_web23/pi107d/server-raw-rtp-summary.json), [Rucksicherung](../tmp/service_web23/pi107d/hardware-result.json), [beendete Beobachter](../tmp/service_web23/pi107d/cleanup.json).


## Kontrollierter SPI-Gegenversuch Pi107dx

Alle fuenf300-s-Abschnitte abgeschlossen, Original-Mini/Pi-Konfiguration danach geprueft wiederhergestellt. PCMA64/Protokoll4/Reserven21-17-22/Quelltask-Prioritaet5 unveraendert.

| Abschnitt | SPI | Verpasste Quelltakte | Fehlende Zeittakte amPi | Mini-Software-Wiedergabeluecken | Max. Aufwachverspaetung |
|---|---:|---:|---:|---:|---:|
| spi_1_mhz_0 | 1 MHz | 11 | 11 | 0 | 47.88 ms |
| spi_4_mhz_1 | 4 MHz | 0 | 0 | 0 | 11.76 ms |
| spi_8_mhz_2 | 8 MHz | 0 | 0 | 0 | 3.56 ms |
| spi_1_mhz_3 | 1 MHz | 24 | 24 | 11 | 43.62 ms |
| spi_4_mhz_4 | 4 MHz | 0 | 0 | 0 | 11.89 ms |

Die Rueckschaltung auf1MHz reproduziert die Aussetzer. Die erfassten Ereignisse zeigen kurze vorherige Quellberechnung und anschliessend zu langes Warten auf erneute Ausfuehrung. Die1MHz-SPI-Ethernet-Anbindung verursacht hier eine lokale Scheduling-/Aufwachverzoegerung, bevor Audiopakete erzeugt werden. Der Ethernet-Empfangstask besitzt laut installiertemSDK Standardprioritaet15 gegenueber5der synthetischen Quelle und verwendet pollendeSPI-Zugriffe. Der genaue innere SDK-Blockierpfad wurde nicht durch einen CPU-Trace identifiziert; die SPI-Taktabhaengigkeit ist durch Hin-/Rueckversuch gemessen. Keine falsche Zuordnung zu verlorenen Netzwerkpaketen oder langsamer Audioberechnung.

Alle drei Abschnitte mit4/8MHz: 0verpasste Quelltakte und0Mini-Software-Wiedergabeluecken in900s. Die beiden1MHz-Abschnitte bleiben als absichtlich reproduzierte Fehlerfaelle erhalten. Die Paketsequenz-Auswertung ist separat in diagnosis-summary.json dokumentiert.

Der anschliessende vollstaendige Wiederholungsversuch traegt die KennungPi107d2 und verwendet4MHz als kleinsten in diesem Vergleich fehlerfreien Takt. Ein gestarteter oder vorbereiteter Lauf ist kein bestandener Zweistunden-/Wiederanlaufnachweis. Die Ursache des urspruenglichen Gespraechsabbruchs bleibt bis zur weiteren Auswertung offen. Keine akustische Freigabe mit dem hardwarelosen Mini.

[Diagnosewerte](../tmp/service_web23/pi107dx/diagnosis-summary.json), [Diagnoseablauf](../tmp/service_web23/pi107dx/campaign.json), [lokale Header](../tmp/service_web23/pi107dx/header-summary.json).


## Gespraechsabbruch: lokaler Wiederanlauf eingegrenzt

Die Auswertung des gescheiterten siebten Rufes zeigt eine2,813-s-Pause Mini->Pi (15:20:53.5085Z bis15:20:56.3219Z). Danach sendet der Mini HELLO mit neuer Transport-Bootkennung4235467560 statt3680014902. Die MCU-Laufzeit bleibt durchgehend; kein kompletter ESP-Neustart. Der Pi-Handshikezaehler steigt exakt um1. Im selben Beobachtungsintervall:46endgueltige Sendefehler (darunter38AUDIO), errno-1,96Mikrofon-Queueverluste und3verpasste Quelltakte. Im Rohmitschnitt fehlen46lokale Sequenznummern. Diese Werte betreffen den gescheiterten Ruf und sind nicht in die47Quelltaktluecken der sechs regulaeren Messfenster einzurechnen.

Nachweisbarer Ablauf: Die Testfirmware ruft Socket.begin() nur beim Wechsel zu netzwerkbereit auf; dort wird eine neue Transport-Bootkennung erzeugt. Beim authentifizierten HELLO einer neuen Bootkennung legt der Pi den Peer neu mit Audio=false/seen=0 an. Die unveraenderte Sprachrichtlinie beendet ein laufendes Gespraech bei nicht bereiter Sprechstelle. Das protokollierte Gespraechsende folgt um15:20:56.6011Z, also rund279ms nach dem HELLO. Der unmittelbare Abbruchpfad ist damit lokal an der Wiederanmeldung eingegrenzt; keine beobachtete erste Stoerung im Hetzner-RTP-Strom oder Neustart des Pi-Tunnels.

Offen bleibt der genaue Ausloeser der kurzen Ethernet-Link-/IP-/Netzwerkbereitschaftsaenderung am Mini. Die alte Firmware hat deren Ereignisfolge nicht aufgezeichnet. SPI-Treiber-/Linkverhalten oder ein elektrisches W5500-Ereignis koennen aus diesen Daten nicht abschliessend getrennt werden. Der neue4MHz-Lauf prueft das Wiederauftreten; Anmelde-, Authentifizierungs- und Sicherheitspruefungen werden fuer den Vergleich nicht gelockert. Die Gegenstelle ist nicht als alleinige Fehlerquelle belegt.

[Zeitfolge und Zaehler](../tmp/service_web23/pi107d/call-abort-diagnosis.json), [lokale Wiederanmeldung](../tmp/service_web23/pi107d/failed-call-handshake.json), [Sendepause und Sequenzluecken](../tmp/service_web23/pi107d/failed-call-local-link.json).
