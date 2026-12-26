# Pi107e: Netzwerk-Neuanmeldung und SDK-Sendefehler am Mini

Copyright (c) 2026 Joerg Harzmann.

## Ergebnis

Der lokale W5500-Sendepfad kann nach bereits erfolgter Paketzustellung einen Fehler melden. Dies wurde mit einer einzigen, ausdruecklich markierten Aufgabenpause gezielt nachgestellt und fuer genau ein Datagramm am Pi nachgewiesen. Der physische Ausloeser der frueheren seltenen Netzwerk-Neuanmeldung bleibt dagegen offen: In dieser Diagnose trat sie nicht erneut auf. Diese Aussagen duerfen nicht als vollstaendige Ursachenbehebung oder neue Serienfreigabe zusammengefasst werden.

## Aufbau und Eingriff

Separater Diagnoselauf Pi107e auf dem Ersatz-Mini ESP32-S3FH4R2 mit USR-ES1/W5500; Mini und Pi ueber Ethernet, Pi ueber LAN zur Hetzner-Pilotzentrale. PCMA64/Protokoll4, Vollduplex, Puffer21/17/22 und Quellprioritaet5 wie Pi107d2b. WLAN beidseitig aus. Synthetische Quelle und Software-Senke; kein Mikrofon, Audio-Controller oder akustischer/AEC-Nachweis.

Isoliertes Ziel `fahrkorb_s3_w5500_probe108`, Version `0.13.4-w5500-probe108`, eigene NVS-Domaene. Build `10629f7a1dc5f9dd191748cd1f86fa8721a331efa9d97bafcaaad906c4d2733b`. SDK-Stand Arduino3.3.11/IDF5.5.5. Offizieller Firmware-Build, Herkunftspruefung, Beleg aller drei fertigen BINs und Ruecklesen der tatsaechlich geflashten Dateien abgeschlossen. Pi-Anwendung nicht geaendert. Pi107d2b bleibt als eigener qualifizierter Messstand erhalten.

Diagnose-Shims delegieren an die originalen SDK-Funktionen fuer MAC-TX, PHY-Linkpruefung, SPI und Timer; originale Rueckgabewerte und Registerdaten bleiben erhalten. Erfasst werden begrenzt128 Ereignisse mit PHY-/Netif-Zustand, SPI-Ergebnissen, TX-Phase und oeffentlicher Transportsequenz. Bei auffaelligem PHY-Wert erfolgen drei zusaetzliche reine Registerlesungen sowie Versions-/Socketstatus-Lesung. Standardmaessig keine eingespritzte Pause. Nur im Kalibrierabschnitt wurde genau ein AUDIO-Sendevorgang nach SEND vor der Bestaetigungspruefung um einen RTOS-Tick angehalten. Die Shims und Zusatzlesungen beeinflussen Laufzeit und Speicher; dieser Lauf ist eine Mechanismusdiagnose, keine unveraenderte Wiederholung des Zweistundennachweises.

## Durchgefuehrte Pruefungen

| Abschnitt | Referenzzeit | Verpasste Quellframes | Fehlframes/Mic-Leerlauf am Pi | Mini-Software-Wiedergabefehler | SDK-TX-Fehler | Externe RTP-Verluste |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Natuerlicher Betrieb, SPI4MHz | 300s | 0 | 0/0 | 0 | 0 | 0 |
| SPI4MHz, einmalige markierte Pause | 30s | 0 | 0/0 | 0 | 1 absichtlich ausgeloest | 0 |
| Natuerlicher Gegenversuch, SPI1MHz | 8x300s=2400s | 45 | 45/45 | 0 | 0 | 0 |

Zaehlerdifferenzen umfassen die archivierten Messfenster einschliesslich weniger Sekunden Randzeit; Referenzsequenzen haben die angegebene Nettodauer. Beide P100-Kontrollrufe vor/nach der Diagnose bestanden im ersten Versuch. Kein ungeplanter Netzwerk-Bereitschaftswechsel, ETH_DISCONNECTED/LOST_IP/STOP oder neuer Handshake innerhalb der Sprachfenster. Zwischen4MHz und1MHz erfolgte ein geplanter Neustart im Leerlauf. Die zwei Mini-Bootkennungen im Mitschnitt entsprechen genau diesen beiden Startphasen.

Keine gemeldeten SPI-Transaktionsfehler und keine ueberlappenden MAC-Sendeaufrufe. Die vier PHY-Abfragen ohne Link waehrend jedes Starts lagen ausschliesslich in der Initialisierung vor dem Linkaufbau; sie sind keine laufenden Verbindungsabbrueche. Keine weiteren PHY-Aenderungen innerhalb der Messfenster. Ein fehlerfreier SPI-Rueckgabecode ist kein elektrischer Integritaetsnachweis, da SPI hier keine CRC-Pruefung bereitstellt.

Am Pi wurden fuer alle drei Transportstroeme, nach Absender und Bootkennung getrennt, null UDP-Sequenzluecken, Duplikate oder Rueckwaertsschritte ermittelt: Mini-Start1 22724Pakete, Mini-Start2 152570Pakete, Pi 176354Pakete. Beide Mitschnittprozesse meldeten null Capture-Drops. Beim Pi->Mini-Strom ist dies ein Sendenachweis am Pi; die Empfangs-/Wiedergabezaehler des Mini sind davon getrennt ausgewertet. Unter1MHz wurden die45 fehlenden Audio-Zeittakte bereits an der Quelle nicht erzeugt; passende45 PLC-Frames am Pi, keine Luecken in den uebergebenen UDP-Sequenzen. Das bestaetigt den Grund,4MHz fuer den geprueften Stand beizubehalten.

## SDK-Fehler: konkreter Pfad und Paketnachweis

Die installierte SDK-Funktion `emac_w5500_transmit` schreibt das Ethernet-Frame in den Chip, aktualisiert TX_WR und startet SEND. Erst danach prueft sie PHY und das TX-Zeitbudget. Bei100Mbit/s betraegt dieses200us. Die Pruefung des SEND_OK-Registers folgt hinter der Abbruchbedingung. Ein bereits versendetes Paket kann deshalb einen Fehler erhalten, wenn die Aufgabe vor dieser Pruefung lange genug unterbrochen wurde.

Kalibrierereignis11, erster Start: AUDIO-Sequenz20385, Transport-Boot1792332908. Gemessene Budgetzeit986us; gesamte originale MAC-TX-Funktion1995us. PHYCFGR=0xff mit gesetztem RST/LINK, PHY-LeseergebnisESP_OK, null SPI-Fehler, SEND-Kommando zuvor abgeschlossen. Danach ESP_FAIL=-1, ohne vorherige Sn_IR-Abfrage. Das grenzt die konkrete Rueckgabe in diesem Versuch auf die Zeitbudget-Abbruchbedingung ein. Genau dieses Datagramm wurde einmal im Pi-Kernel aufeth0 gefunden. Kein dazugehoeriger fehlender Audioframe, kein Mic-Leerlauf, keine PLC und kein externer RTP-Verlust im Kalibrierfenster.986us ist ein internes Treiberintervall und keine Sprach- oder Netzlaufzeitmessung.

Rueckgabekette: `ESP_FAIL` aus dem Ethernet-Treiber wird in `ethernetif.c` zu `ERR_IF` und in lwIP `err.c` zu `errno=-1`. `NetworkUDP.endPacket` meldet damit einen fehlgeschlagenen `sendto`; die Station erfasst EndPacket-Stufe3. Das ist eine lokale Netif-Fehlerrueckgabe. Es ist weder eine explizite Hetzner-Ablehnung noch die Speicherfehlerkennung ENOMEM.

Der fruehere einzelne SDK-Fehler aus Pi107d2b bleibt separat: Damals waren alle732Datagramme des Fehlerintervalls am Pi vorhanden, aber keine PHY-/Deadline-Spur aufgezeichnet. Der neue Versuch belegt einen passenden Fehlermodus. Er beweist nicht rueckwirkend, dass der damalige Einzelfall exakt denselben Zweig genommen hat; auch ein fluechtiger PHY-Lesewert waere ohne die damalige Detailspur nicht auszuschliessen. In Pi107e gab es keinen spontanen SDK-TX-Fehler.

Gezielter weiterer Softwareansatz ist die SDK-Abschlusspruefung: SEND_OK vor einer allein zeitbedingten Fehlerrueckgabe auswerten, veraltete Bestaetigungsbits sauber behandeln und echte Link-/SPI-/Pufferfehler weiterhin melden. Kein pauschales Ignorieren von ESP_FAIL und keine blinde Wiederholung eines mehrdeutig bereits versendeten Pakets. Eine solche Treiberaenderung wurde hier nicht in den qualifizierten Stand uebernommen.

## Netzwerk-Neuanmeldung: belegter Softwarepfad, offene erste Ursache

Im alten abgebrochenen Pi107d-Ruf:2,813s Sendepause,46fehlende lokale Sequenznummern passend zu46endgueltigen Sendefehlern,96Mic-Queueverluste; danach HELLO mit neuer Transport-Bootkennung bei durchgehender MCU-Laufzeit. Der Pi setzte die Peerbereitschaft zurueck und der laufende Ruf endete rund279ms danach. Die laengste Heartbeatpause lag unter der normalen5s-Offlinegrenze; es gab keinen vorangehenden belegten Hetzner-Abbruch. Details bleiben im [urspruenglichen Bericht](PI107D_ETHERNET_COMPARISON.md).

Die Mini-Firmware erzeugt diese neue Transportkennung bei `socket.begin` im Uebergang von nicht bereit zu bereit. Bereitschaft erfordert Netzwerkinitialisierung, `ETH.linkUp()`, `ETH.hasIP()` und gueltige Konfiguration. `ETH.linkUp()` fragt in diesem SDK den Netif-up-Zustand ab. Bei statischer IP bleibt das Static-IP-Bit bei normalem Disconnect erhalten; eine DHCP-Leaseerneuerung ist hier nicht die passende Erklaerung. Ohne Konfigurationsaenderung ist ein kurzzeitig negativer Netif-/Linkzustand der naheliegende Ausloeser dieses Pfades.

Die urspruengliche Spur enthaelt den negativen Bereitschafts-/PHY-Wert jedoch nicht. Damit sind ein echter PHY-/Kabel-/Switch-Linkverlust, W5500-Reset/Versorgung oder ein fehlerhafter PHY-SPI-Lesewert nicht eindeutig getrennt. Auch der neue40-Minuten-Gegenversuch mit1MHz brachte keine Wiederholung. Eine konkrete elektrische Ursache oder ein bestimmter SDK-PHY-Fehler ist deshalb nicht bewiesen und nicht als behoben zu bezeichnen.

Fuer einen weiteren instrumentierten Nachstellversuch sind Diagnosefirmware und Auswertung fuer Netif-/PHY-/SPI- und TX-Ereignisse mit Originalwerten vorbereitet. Nach der Ruecksicherung ist diese Aufzeichnung nicht mehr aktiv. Ein einzelner falscher PHY-Wert mit sofort gueltigen Wiederholungslesungen spricht fuer einen kurzen PHY-/Lese-/SPI-Transienten, beweist aber allein noch keinen elektrischen Fehlerort; wiederholt fehlender Link bei gueltiger Chipversion muss mit Switch-Port-/Kabel-/Versorgungsbeobachtung abgeglichen werden. Eine Spannungsmessung oder Oszilloskopaufnahme ersetzt der Softwaretrace nicht. Authentifizierung, Sequenzpruefung und sicherheitsgerichtetes Ruecksetzen der Peerbereitschaft wurden nicht gelockert.

## Ruecksicherung und Belege

Original-Mini vollstaendig4MiB wiederhergestellt und vollstaendig zurueckgelesen; SHA identisch zur frischen Originalsicherung, alle drei originalen Firmware-BINs erneut mit passendem Quell-/Buildbeleg geprueft. Mini wie vor dem Versuch im Download-ROM. Alle112Pi-Anwendungsdateien und die urspruengliche Pi-Konfiguration geprueft, WLAN weiterhin aus. Pilot:0Sessions/0Kanaele/0Bench-Rufe. Eigene Mitschnitte beendet und der eigene Testgegenstellenprozess tatsaechlich beendet. Keine Pi107e-Testprozesse mehr aktiv.

Maschinenbelege im Arbeitsbaum: `tmp/service_web23/pi107e/driver-diagnosis.json`, `campaign.json`, `pi-packets.jsonl`, `calibration-packet-received.json`, `cleanup.json`, `final-system-proof.json`. Build-/Quell-/Flash-Originalbelege bleiben privat ausserhalb des Repositorys. Diese Diagnose wird nicht in die Statistik von Pi107d2b eingerechnet.
