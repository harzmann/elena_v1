# Pi107g: Wiederholung mit Mini-Buero-WLAN, Pi weiter ueber LAN

Copyright (c) 2026 Joerg Harzmann.

## Ergebnis

Der vollstaendige Pruefablauf mit7200s Referenzsprache,540s Einzelruf, echten Pi-/Mini-Neustarts,300s Nachlauf und vierP100-Kontrollrufen ist abgeschlossen. Verbindung und Wiederanlauf waren stabil; der Sprachweg war nicht fehlerfrei. Im Hauptlauf fehlten am Pi fuenf AUDIO-Datagramme aus dem Mini, im langen Einzelruf ein weiteres. Die jeweils erzeugten Pakete waren vom Mini-SDK als erfolgreich uebergeben protokolliert. Eine zusaetzliche Mini-Wiedergabeluecke im Hauptlauf passt genau zu einem vom Pi uebersprungenen20-ms-Medientakt. Sie wird nicht als nachgewiesener weiterer WLAN-Paketverlust gezaehlt.

Pi107f mit Ethernet bleibt im Vergleich fehlerunauffaelliger. Der aktuelle WLAN-Lauf zeigt weniger Uplink-Verluste als Pi107c, jedoch einen zusaetzlichen Pi-Scheduling-/Mini-Zeitachsenbefund. Unterschiedliche Funk-/Internetlast der getrennten Laeufe verhindert eine pauschale Ursache-Wirkungs-Zuordnung.

## Gleicher Aufbau und abgegrenzte Aenderung

Vom Nutzer ausdruecklich bestaetigt: derselbe Ersatz-Mini -> Buero-WLAN -> Buero-AP/LAN -> unveraenderter Pi107 -> LAN/Internet -> Hetzner-Pilotzentrale. Pi-WLAN und Service-AP aus. Der W5500 bleibt physisch angeschlossen, wird ueberRESET inaktiv gehalten und nicht als Netzwerk-/SPI-Geraet initialisiert. Seine SDK-Zeitlimitkorrektur ist fuer den WLAN-Sendepfad nicht anwendbar.

Separates Ziel `fahrkorb_s3_wlan_compare110`, Version `0.13.6-wlan-compare110`, Build `c045b893cac5fe5f32f432590fec9e5d121fc7119c45589c26325c77596da33d`. Die Funktionen fuer Quelltask, Medienkontext, Codec-/Sendelogik und Wiedergabe-/Timing stimmen textidentisch mit Pi107f ueberein. PCMA64/Protokoll4/Vollduplex, Reserven21/17/22 und Quellprioritaet5 unveraendert. Keine neue Pufferreserve oder Audioverzoegerung. Kein echtes Audio/AEC und kein physischer Alarmeingang am Mini.

WLAN b/g/n,2,4GHz, gemessen aufKanal1 am BSSID3C:A6:2F:A4:D1:4F, staerkster passender AP wie bei Pi107c. RSSI im Hauptlauf -53 bis -51dBm, Energiesparmodus aus. Kein AP-Wechsel, kein gemeldeter Disconnect oder manueller Reconnect. Stabile Assoziation und guter gemessener RSSI sind kein Nachweis verlustfreier Datagrammzustellung. Die60s-Stabilitaetspruefung und30sVorlauf waren bestanden.

## Phasen

| Phase | Referenzzeit | Referenzframes | Fehlframes am Pi | Fehlframes am Mini | Ausgelassene Pi-Medientakte | Externe RTP-Verluste |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hauptlauf | 7200 s | 360000 | 5 | 1 | 1 | 0 |
| Langer Einzelruf | 540 s | 27000 | 1 | 0 | 0 | 0 |
| Nach echten Neustarts | 300 s | 15000 | 0 | 0 | 0 | 0 |
| Vorlauf | 30 s | 1500 | 0 | 0 | 0 | 0 |

Der Hauptlauf besteht wie Pi107f aus24getrennten300-s-Rufen und ist kein einzelner Zweistundenruf. Die Referenzquellen aller Fenster haben vollstaendige fortlaufende Indizes. Zaehlerdifferenzen erfassen die archivierten Messfenster einschliesslich weniger Sekunden Randzeit; Referenzsequenzen haben die angegebene Nettodauer.

Alle Phasen:0endgueltige oder voruebergehende SDK-Sendefehler,0verpasste Mini-Quelltakte,0Mic-/RX-/Wiedergabe-Queueueberlaeufe,0verspaetete lokale Audioframes und0zusaetzliche Zeitachsenverschiebung. Die fehlenden Originalframes wurden durch PLC ersetzt: insgesamt6am Pi und1am Mini, keine vollstaendig ausgeblendeten PLC-Frames. Dies stellt die Originalsprache nicht wieder her; eine hoerbare Stoerung wurde mangels akustischer Messung nicht beurteilt.

P100 vor/nach Hauptlauf, nach Neustarts und abschliessend jeweils erster Versuch. Neuer Pi-OS-Boot und zurueckgesetzte MCU-Laufzeit mit erneuter Bereitschaft belegen beide echten Wiederanlaeufe. Der300-s-Nachlauf blieb fehlerfrei. Keine ungeplante Neuanmeldung; alle10WLAN-/Transportereignisse beider MCU-Startphasen lueckenlos abgeholt, First-Fault-Latches leer. Die alte seltene W5500-Neuanmeldung wurde in diesem anderen Transportpfad nicht reproduziert.

## Wo die Fehler liegen

**Mini -> Pi:** Hauptlauf5AUDIO-Pakete, Zusatzruf1AUDIO-Paket im Pi-Kernel-Mitschnitt nicht vorhanden. Sender-Sequenzaudit fuer alle6: erzeugt, ein Sendeversuch, EndPacket-Stufe3, errno0, Ergebnis vom SDK angenommen. Keine Mini-Quelltaktluecke oder passende lokale Sender-Queueablehnung. Alle drei Mitschnittbeobachter melden0Aufzeichnungsverluste. Die Pakete fehlen vor unserer Pi-Socket-/Audioverarbeitung. Der genaue Teil zwischen ESP-WLAN-Treiber, Funk, AP, LAN-Weiterleitung und Pi-NIC bleibt ohne weiteren Messpunkt offen. Kein Beweis einer alleinigen AP-Schuld.

**Pi -> Mini:** Im Fenster `endurance_20` steigt der Pi-Zaehler `media_schedule_missed` um1 und der Mini-Zaehler fuer fehlende Audiozeitplaetze im selben ersten Beobachtungsintervall ebenfalls um1. Der tatsaechlich laufende, per Hash gepruefte Pi-Code erhoeht bei einem ausgelassenen Medientakt die Audioframe-Nummer vor dem naechsten Senden um die ausgelassenen Plaetze. Damit entsteht die eine Luecke bereits in der Pi-Sendezeitachse. Dazu passen0fehlende Pi-Sendesequenzen am Pi-Mitschnitt sowie0Mini-Authentifizierungs-/Sequenzablehnungen und0Mini-RX-Queuedrops. Es ist kein zusaetzlicher nachgewiesener WLAN-Downlink-Paketverlust. Der genaue Ausloeser des einzelnen Pi-Schedulingaussetzers wurde nicht durch einen CPU-/Eventloop-Trace erfasst.

**Pi <-> Hetzner:**0RTP-Sequenzluecken oder Duplikate am Protokoll-Relay vor Asterisk,0erfasste RTP-Verluste/Verspaetungen/Ueberlaeufe im Pi. Dies bedeutet nicht, dass die urspruengliche Sprache vom Mini verlustfrei war: Der Pi sendete fuer lokal fehlende Originalframes PLC-Ersatz weiter.

## Vergleich der zweistuendigen Hauptlaeufe

| Aufbau | Fehlende Uplink-AUDIO-Pakete am Pi | Pi-Fehlframes | Pi verspaetet | Mini-Fehlframes | Pi-Medientakte ausgelassen | RTP extern verloren |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pi107c: frueherer Mini-WLAN-Lauf | 15 | 28 | 5 | 0 | 0 | 0 |
| Pi107f: Mini/W5500-Ethernet | 0 | 0 | 0 | 0 | 0 | 0 |
| Pi107g: neuer Mini-WLAN-Lauf | 5 | 5 | 0 | 1 | 1 | 0 |

Alle drei Hauptlaeufe7200s/360000Referenzframes. Verlorene Datagramme, verspaetete Pakete und bereits an der Quelle fehlende Audiozeitplaetze sind unterschiedliche Zaehler. Pi107g ist nicht als durch die W5500-SDK-Korrektur verbessertes WLAN zu interpretieren; diese Korrektur ist nicht im WLAN-Pfad aktiv. Die Funk-/Internetlast der getrennten Messungen ist nicht identisch garantiert.

Groesste lokale AUDIO-Ankunftspause im Hauptlauf: Mini->Pi 225.7ms gegenueber72,4ms bei Pi107f; Pi->Mini 37.0ms. Bei Pi107c lag die Mini->Pi-Pause bei586,9ms. Hier kamen0verspaetete lokale Frames hinzu; die sechs fehlenden Uplink-Datagramme wurden im gesamten Mitschnitt nicht spaeter gefunden.

## Puffer, Ressourcen und Messgrenzen

Reserven und nominale erste Pufferwartezeiten wie zuvor: abwaerts720ms, aufwaerts420ms. Hauptlauf: beobachtete mittlere Queue-Verweilzeit am Pi-RTP-Puffer 410.0ms und im Mini-Wiedergabepuffer 329.4ms; keine akustische Gesamtlatenz. Keine zusaetzliche Zeitachsen-Nachfuehrung. Die SSH-Clock-Beobachtungen wurden am Ende wiederholt, ohne Uhren zu verstellen. PC-Zeitstempelaufloesung und beobachtete Drift sind konservativ als Unsicherheit der Fensterraender dokumentiert; ein gemeldetes0ms-RTT am PC bedeutet nicht physikalisch0ms. Interne Sequenzluecken werden gegen den ganzen Mitschnitt gegengeprueft.

Linux-UDP:0InErrors/RcvbufErrors/SndbufErrors/MemErrors. Ein erwarteter SSH-Beobachtungsfehler waehrend des geplanten Pi-Neustarts, keiner ausserhalb. Der generische eth0-RX-Dropzaehler erhoehte sich im gesamten Ressourcenintervall um137; dies ist keine Zuordnung zu einem bestimmten Sprachpaket. Keine Capture-Drops. Kleinster erfasster freier interner Mini-Speicher im Hauptlauf 210884Byte; niedrigster seit Boot gemerkter Stand 155028Byte. Keine nachgewiesene fehlgeschlagene Speicherreservierung in diesem Lauf.

Das Ergebnis ist eine vollstaendig ausgefuehrte synthetische Sprach-/Netzwerk-/Wiederanlaufpruefung mit verbleibenden Sprachverlusten und einem Pi-Schedulingbefund. Es ist kein Nullfehler-Ergebnis, keine akustische/AEC-Abnahme und keine Serienfreigabe. Der Ethernet-Lauf Pi107f bleibt die fehlerunauffaelligere Messreferenz.

## Endzustand und Belege

Offizieller identifizierter Firmware-Build, Herkunfts-/Quellpruefung und alle3fertigenBINs geprueft; geflashte Dateien rueckgelesen. Aktueller Firmware-Quellbestand stimmt mit dem getesteten eingefrorenen Build ueberein. Original-Mini vollstaendig4MiB wiederhergestellt/rueckgelesen und alle3Original-BINs erneut geprueft. Mini wie vor dem Test im Download-ROM. Alle112Pi-Anwendungsdateien und die urspruengliche Konfiguration geprueft; Pi-WLAN aus, Pilot0Sessions/0Kanaele/0Bench-Rufe. Eigene Gegenstelle und beide Pi-Mitschnittprozesse tatsaechlich beendet; Server-Mitschnitt beendet.

[Pruefplan](PI107G_TESTPLAN.md), [Phasen](../tmp/service_web23/pi107g/summary.json), [Vergleich](../tmp/service_web23/pi107g/comparison-pi107c-pi107f.json), [lokale Paketklassifikation](../tmp/service_web23/pi107g/header-summary.json), [RTP vor Asterisk](../tmp/service_web23/pi107g/server-raw-rtp-summary.json), [WLAN-/Senderdiagnose](../tmp/service_web23/pi107g/radio-summary.json), [Pi-Quelltaktzuordnung](../tmp/service_web23/pi107g/downlink-source-tick-proof.json), [Endzustand](../tmp/service_web23/pi107g/final-system-proof.json). Private Originale und Herkunfts-/Buildbelege bleiben ausserhalb des Repositorys. Fruehere Laeufe bleiben unveraendert.
