# Pi107c: Ersatz-Mini im Vergleich zu Pi107b

Copyright (c) 2026 Joerg Harzmann.

23.12.2026. **Pruefablauf abgeschlossen; urspruenglicher Waveshare-/Pi-Betrieb wiederhergestellt und abschliessender P100-Kontrollruf im ersten Versuch erfolgreich.**

Gleicher logischer Aufbau: Sprechstelle ueber Buero-WLAN, unveraenderter Pi107 als Sprachzentrale ueber LAN zur Hetzner-Pilotzentrale; Pi-WLAN/Service-AP aus, Web-UI aktiv. Durchgaengig PCMA64, Vollduplex, Protokoll4 mit Zeitachse und derselben PLC. Reserven Pi-RTP / Sprechstelle / Pi-Mikrofon 21/17/22 Frames. Der Hauptlauf umfasst wie Pi107b24Rufe mit je300s Referenzsprache; zusaetzlich30s Vorlauf,540s Einzelruf und nach echten Pi-OS-/Mini-Neustarts300s Sprache. Alle Referenzsequenzen vollstaendig gesendet.

| Messung im Hauptlauf | Pi107b: Waveshare | Pi107c: Ersatz-Mini |
|---|---:|---:|
| Referenzsprache / Frames | 7200 s / 360000 | 7200 s / 360000 |
| Externe RTP-Verluste / zu spaet / Ueberlauf | 0 / 0 / 0 | 0 / 0 / 0 |
| Fehlende AUDIO-Pakete im Pi-Kernel-Mitschnitt | 6 (+1 Randereignis) | 15 |
| Fehlende lokale Audio-Zeittakte am Pi | 11 | 28 |
| Zu spaet am Pi eingegangene Audioframes | 4 | 5 |
| PLC-Frames am Pi | 11 | 28 |
| Fehlende Wiedergabeframes Fahrkorb / Mini | 2 | 0 (Software) |
| Groesste AUDIO-Ankunftspause am Pi | 488.9 ms | 586.9 ms |
| Zusaetzliche Zeitachsen-Nachfuehrung | 0 ms | 160 ms |
| Voruebergehende Sendeablehnungen / final verworfen | 0 / 0 | 20 / 0 |
| P100-Kontrollrufe | 4/4, erster Versuch | 4/4, erster Versuch |
| Pi-OS- und Sprechstellen-Neustart | bestanden | bestanden |

Die Rohmitschnittfenster und Zaehler-Schnappschuesse haben leicht unterschiedliche Randzeiten: Bei Pi107b liegen sechs belegte AUDIO-Luecken innerhalb der Headerfenster und ein weiteres fehlendes AUDIO-Randereignis separat vor. Die zuvor genannte Gesamtzahl7 schliesst dieses Randereignis ein. Bei Pi107c fehlen innerhalb der Fenster15AUDIO und1HEARTBEAT. Alle16Pakete wurden laut Senderaudit vom SDK angenommen und fehlen im Pi-Kernel-Mitschnitt. Das trennt ESP-Treiber/MAC, Funk, AP, LAN und Kernel-Zulieferung noch nicht weiter auf.

**Verlust und Verzoegerung getrennt:** Die28amPi fehlenden Audio-Zeittakte sind keine28belegten UDP-Paketverluste. Zusaetzlich zu den Paketluecken wurden5verspaetete Frames und eine Nachfuehrung um8Frames erfasst. PLC erzeugte Ersatz, rekonstruiert aber keine verlorene Originalsprache. Die beobachteten8PLC-Frames mit Nullausgabe sind wegen der geplanten Ruhephasen des synthetischen Testtons kein direkter Nachweis einer hoerbaren160-ms-Luecke.

Im Fenster endurance_08 erschien eine587-ms-Lieferpause bereits im Kernel-Mitschnitt. Gleichzeitig trat im Mini eine temporaere UDP-Sendeablehnung mit errno12(ENOMEM) auf:20fehlgeschlagene Versuche, ein erfolgreich nachgereichtes Datagramm, maximal47,405ms interne Wartezeit, maximal3wartende Datagramme. Keine abgelaufenen oder wegen voller Warteschlange endgueltig verworfenen Sendungen. Ein ursachlicher Zusammenhang mit der160-ms-Nachfuehrung ist nicht abschliessend belegt. Freier Gesamtspeicher allein schliesst einen Engpass bestimmter Socket-/WLAN-Ressourcen nicht aus; die genaue fehlgeschlagene Reservierung wurde nicht instrumentiert.

**Verzoegerung:** Die nominelle erste Pufferwartezeit bleibt abwaerts720ms(Pi+Sprechstelle), aufwaerts420ms(Pi-Mikrofonpuffer). In einem Hauptlauf-Ruf kam aufwaerts durch Nachfuehrung160ms hinzu; in den zusaetzlichen540s und im Nach-Neustart-Ruf keine neue Nachfuehrung. Die spaeter weiter angezeigte globale Maximalmarke8 ist keine erneute Verzoegerung im540-s-Ruf. Senderwartezeit, Nachfuehrung und Netzwerkpause duerfen nicht pauschal addiert werden. Gemessene mittlere Aufenthaltszeit Pi-RTP / Sprechstelle: Pi107b 407.1 / 330.3ms, Pi107c 409.7 / 330.3ms. Keine akustische Ende-zu-Ende-Latenzmessung.

**Weitere Pruefungen:**540s Einzelruf Pi107c ohne neue lokale Fehlframes(Pi107b1);300s nach beiden Neustarts Pi107c1fehlender lokaler Audio-Zeittakt(Pi107b2). In beiden Zusatzphasen extern0RTP-Verluste und Mini/Sprachstellen-Empfang0fehlende Wiedergabeframes. Die Neustarts sind ueber geaenderte Pi-Bootkennung und zurueckgesetzte Mini-Laufzeit belegt. Alle vier vorgesehenen P100-Pruefungen in beiden Laeufen im ersten Versuch erfolgreich.

**Grenzen des Vergleichs:** Der Ersatz-Mini hatte im Hauptlauf0WLAN-Trennungen,0verpasste synthetische Quell-Zeitschlitze,0Mikrofon-Queueverluste und keine unerwarteten Neustarts. Seine Empfangspegel lagen bei -64..-62dBm, bei Pi107b -43..-41dBm. Der gleiche AP-Netzweg ist kein kontrolliert identischer Funkpegel oder identische Fremdbelegung. Mini-Antennen-/Boardaufbau, Standort und fehlende DSP-/Displaylast bleiben Einflussfaktoren. Die Fehler des nach Benutzerangabe defekten alten Mini sind nicht in Pi107c eingerechnet.

Der Mini erzeugt und verbraucht Samples in Software, ohne Audiocontroller, I2S, Mikrofon, Lautsprecher oder echte AEC. Seine USB-Diagnose meldet aec_enabled=false/aec_ready=false; die alten Protokoll-Kompatibilitaetsbits kennzeichnen ausschliesslich den rueckkopplungsfreien synthetischen Vollduplex-Generator. Die Werte sind ein Netzwerk-/Softwarevergleich und keine akustische Bewertung. Im Hauptlauf blieben 211064..217820Byte internes SRAM frei; niedrigste seit Boot gemeldete Marke 190632Byte. Physische ADC-/DAC-Unter-/Ueberlaeufe sind beim Mini nicht anwendbar, keine gemessenen Nullwerte.

**Beobachtungsgrenzen:** Alle drei Paketbeobachter melden0Socket-Mitschnittverluste. Linux-UDP-Fehler0. 107generische NIC-rx_dropped-Inkremente betreffen die weitere Beobachtungszeit; die Stichproben innerhalb der Hauptlauf-Fenster ergeben 0. Daraus folgt keine Zuordnung dieser generischen Zaehler zu Sprachpaketen. Viele groessere lokale Lieferpausen zeigen in beiden Laeufen eine periodische zeitliche Haeufung mit unterschiedlicher Phase. Das ist ein weiterer Diagnosehinweis, kein Nachweis fuer AP, Pi oder Mini als alleinige Ursache.

**Bewertung:** Der ausgetauschte Mini haelt den WLAN-/Sprachbetrieb und beide Wiederanlaeufe. Im lokalen Uplink war Pi107b in diesem Vergleich fehleraermer; die Audiohardware ist damit keine notwendige Voraussetzung fuer solche Lieferluecken. Der Mini-Empfang war im Softwaretest unauffaellig. Keine neue akustische oder produktive Freigabe und keine allgemeine Entscheidung ueber die Eignung einer ESP32-Zentrale: In beiden Versuchen war die Zentrale ein Pi.

**Endzustand:** Original-Mini-Flash4MiB wiederhergestellt und rueckgelesen, Mini im Download-Modus; Original-Waveshare-Flash8MiB und alle drei BINs gegen denselben qualifizierten Pi107b-Stand geprueft. Unveraenderte Pi-Anwendung(112Dateien) und4Systemdateien, urspruengliche Konfiguration, LAN aktiv, Pi-WLAN/Service-AP aus. Abschliessender normaler P100-Kontrollruf im ersten Versuch erfolgreich; keine offenen Pilot-Sprachsitzungen. Eigene Testsender und Paketbeobachter beendet.

[Vergleichsdaten](../tmp/service_web23/pi107c/comparison-pi107b.json), [Phasen und Ressourcen](../tmp/service_web23/pi107c/summary.json), [lokale Paketklassifikation](../tmp/service_web23/pi107c/header-summary.json), [RTP vor Asterisk](../tmp/service_web23/pi107c/server-raw-rtp-summary.json), [Pruefablauf und Neustarts](../tmp/service_web23/pi107c/campaign.json), [Rucksicherung](../tmp/service_web23/pi107c/hardware-result.json), [abschliessender P100-Kontrollruf](../tmp/service_web23/pi107c/restored-p100-check.json), [beendete Beobachter](../tmp/service_web23/pi107c/cleanup.json).
