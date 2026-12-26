# SRAM-Messung und Zuordnung der Reservierungsfehler

Stand: 19.12.2026. Zentrale **0.11.34**, Fahrkorb unverändert **0.11.22**. Diagnosefehler behoben; vier angeforderte Profile sowie eine Standard-Wiederholung vollständig gemessen. Die Untersuchung ist keine Freigabe der Sprachqualität: verbliebene Übertragungs- und Wiedergabefehler stehen unten getrennt von den Speicherfehlern.

**Messstand und Betriebsstand unterscheiden sich:** Die folgenden Werte wurden mit dem korrigierten Diagnosebuild 0.11.34 erfasst. Nach der Messung wurde die Zentrale auf den bisherigen Betriebsstand **0.11.32 ohne die zusätzliche Diagnoseinstrumentierung** zurückgesetzt. So bleibt deren Zusatzverbrauch nicht im normalen Betrieb aktiv. Alle drei Images wurden vollständig zurückgelesen und gegen die geprüften Dateien verglichen; Gerätekonfiguration und frischer Prüfruf sind bestätigt. Der getestete Entwicklungsstand 0.11.34 mit den vier USB-Testprofilen bleibt im Arbeitsbaum und als geprüftes Image erhalten. Die neuen Testprofilbefehle sind im installierten Stand 0.11.32 nicht enthalten.

## Speichervergleich

Alle Werte in **KiB (1.024 Byte)**. Derselbe Build besitzt einen internen, byteweise nutzbaren Heap von **281.776 Byte / 275,2 KiB**. Die physischen 512 KB SRAM sind nicht vollständig als dynamischer Heap verfügbar. Die Tabelle enthält den internen Heap; **112.560 Byte statische interne Daten** liegen zusätzlich außerhalb dieser Heapbilanz. Physisch vorhanden sind außerdem 8 MB PSRAM, davon meldet der Build rund 6,44 MiB als PSRAM-Heap.

Leerlauf: Median aus drei vollständigen Aufnahmen über etwa 30 Sekunden, mit beobachtetem Bereich. Sprache: direkte freie-SRAM-Abfragen etwa alle zehn Sekunden während derselben dreiminütigen Vollduplex-Referenzsequenz. Der Sprach-Minimalwert ist der kleinste **abgetastete** Wert; kürzere Spitzen können dazwischenliegen.

| Profil | Intern belegt, Leerlauf | Intern frei, Leerlauf (Bereich) | Intern frei bei Sprache (Min.–Max.) | PSRAM frei, Leerlauf |
|---|---:|---:|---:|---:|
| Standard | 247,3 | 27,8 (27,8–31,2) | 16,7–29,0 | 4.61 MiB |
| Ohne Display/AP, mit Web | 207,4 | 67,7 (67,7–71,3) | 57,4–68,9 | 6.07 MiB |
| Ohne Display, mit AP/Web | 213,3 | 61,9 (61,9–65,3) | 56,5–62,8 | 6.07 MiB |
| Ohne Display/AP/Web | 202,4 | 72,7 (72,7–72,7) | 63,0–73,4 | 6.10 MiB |
| Standard, Wiederholung | 247,1 | 28,0 (28,0–31,4) | 18,1–31,3 | 4.61 MiB |

Die Größenordnung der Entlastung im Leerlauf beträgt gegenüber dem ersten Standard: etwa **34 KiB ohne Display**, etwa **40 KiB ohne Display/AP mit Web** und etwa **45 KiB ohne Display/AP/Web**. Netzwerk- und HTTPS-Zustände verursachen Schwankungen; einzelne Byte-Differenzen sind keine festen Bauteilgrößen.

| Profil | Größter freier interner Block, Leerlauf | Intern DMA-fähig frei, Leerlauf | SDK-Minimalreserve nach Sprachlauf |
|---|---:|---:|---:|
| Standard | 12,5 | 20,2 | 2,4 |
| Ohne Display/AP, mit Web | 31,0 | 60,2 | 3,4 |
| Ohne Display, mit AP/Web | 31,0 | 54,3 | 28,2 |
| Ohne Display/AP/Web | 31,0 | 65,2 | 4,2 |
| Standard, Wiederholung | 10,5 | 20,5 | 0,4 |

Die SDK-Minimalreserve summiert die seit dem jeweiligen Neustart aufgetretenen Mindestwerte der einzelnen Heaps. Sie umfasst auch den Start und Gesprächsaufbau und ist **keine gleichzeitig gemessene Gesamtreserve ausschließlich während der Referenzsequenz**. Für eine DMA-Anforderung zählen außerdem die passenden Fähigkeiten und ein ausreichend großer zusammenhängender Block. Mehrere MB freies PSRAM ersetzen diese Voraussetzung nicht.

Alle Speicher- und Transportwerte als Byte-/Zähler-Tabelle: [Profilvergleich-CSV](../tmp/service_web23/sram78/profiles.csv).

## Interner Heap je Aufgabe

Momentaufnahmen, **KiB**, einschließlich des jeweils eigenen Heap-Stackblocks. Stacks wurden vom reservierenden Ersteller auf ihre tatsächliche Aufgabe umgebucht; die Summe bleibt dabei unverändert. Sonstige gemeinsame Startressourcen bleiben beim Ersteller. Dies ist daher keine vollständige semantische Zuordnung aller Treiberressourcen zu ihrer späteren Nutzung. Heap-Verwaltungsstrukturen und die Eigentümerpräfixe stehen gesondert außerhalb der Aufgabensummen. Statische Daten sind ebenfalls nicht enthalten.

| Aufgabe / Gruppe | Standard | Ohne Display/AP, Web | Ohne Display, AP/Web | Ohne Display/AP/Web |
|---|---:|---:|---:|---:|
| `loopTask` | 48,9 | 48,8 | 48,9 | 45,4 |
| `display_io` | 44,5 | 10,8 | 10,8 | 10,8 |
| `elena_https` | 30,0 | 30,0 | 30,0 | 29,7 |
| `wifi` | 29,4 | 24,1 | 29,5 | 23,9 |
| `elena_voice` | 19,9 | 19,9 | 19,7 | 19,7 |
| `sd_logger` | 12,2 | 12,2 | 12,2 | 12,2 |
| `esp_timer` | 9,0 | 9,0 | 9,0 | 9,0 |
| `ipc0` | 6,0 | 6,0 | 6,0 | 6,0 |
| `sys_evt` | 5,2 | 5,1 | 5,2 | 5,1 |
| `tiT` | 4,9 | 4,8 | 4,9 | 4,9 |
| `arduino_events` | 4,4 | 4,3 | 4,4 | 4,3 |
| `stationRx` | 4,3 | 4,3 | 4,3 | 4,3 |
| `rtpRx` | 4,2 | 4,2 | 4,2 | 4,2 |
| `Tmr Svc` | 3,1 | 3,1 | 3,1 | 3,1 |
| `unmapped_or_deleted` | 2,5 | 2,5 | 2,5 | 2,5 |
| `boot_or_untracked` | 2,3 | 2,3 | 2,3 | 2,3 |
| `ipc1` | 2,1 | 2,1 | 2,1 | 2,1 |
| `IDLE1` | 1,1 | 1,1 | 1,1 | 1,1 |
| `IDLE0` | 1,1 | 1,1 | 1,1 | 1,1 |
| `httpd` | 0,2 | 0,2 | 0,2 | – |
| Heapverwaltung / Eigentümerpräfixe / zeitlicher Erfassungsversatz | 12,1 | 11,4 | 11,7 | 10,7 |

Die Aufgabenwerte und die Verwaltungsdifferenz beziehen sich auf die letzte vollständige Aufnahme je Profil. Die Speicher-Gesamttabelle verwendet dagegen den Median aus drei Aufnahmen; kleine Abweichungen zwischen beiden Darstellungen sind deshalb möglich. Der Heap-Walk und die anschließenden Summenabfragen sind gegenüber den anderen CPU-Aufgaben keine globale atomare Momentaufnahme.

`display_io` bleibt ohne Display bestehen, weil diese Aufgabe auch I/O und RTC bedient. Der HTTP-Stack liegt im PSRAM. Aufgaben-Stackblöcke enthalten zusätzlich zum konfigurierten Nutzstack gegebenenfalls SDK-/Ausrichtungsanteile. Freie Stackreserve und reservierter Heapblock dürfen daher nicht als exakt gegensätzliche Nutz-/Belegtgrößen interpretiert werden.

Vollständige Byte-Werte, eigene Stackblöcke und kleinste freie Stackreserven vor/nach Sprache: [Aufgaben-CSV](../tmp/service_web23/sram78/tasks.csv). Eine vollständige Heapdurchsuchung erfolgt ausschließlich im Leerlauf. Während Sprache werden Gesamtreserven und begrenzte Fehleraufzeichnungen erfasst; die Aufgabentabellen sind keine lückenlosen Live-Heap-Spitzenwerte pro Aufgabe.

## Statische interne Daten

Die ELF-Sektionen `.dram0.data`, `.dram0.bss` und `.noinit` belegen zusammen **112.560 Byte**. Wesentliche enthaltene Posten, nicht zusätzlich zu dieser Summe addieren:

| Posten | Byte |
|---|---:|
| Sechs Konfigurationskopien (`cfg`. Hardware. Display. HTTPS. Cloud-Sprache. SIP) | 32.784 |
| RTP-Jitterpuffer | 5.224 |
| Interrupt-Stacks (`port_IntStack`) | 4.192 |
| WLAN-Verbindungsverwaltung (`g_cnxMgr`) | 3.880 |
| Feste Fehler-Aufrufkettengruppen (`heap38::sites`) | 2.176 |
| Stations-Socket | 1.724 |
| Zwei generische RTP-Empfangsarbeitsbuffer | 3.040 |
| RTP-Datagramm-Arbeitsbuffer | 1.500 |

Diese Daten bleiben auch bei nicht initialisiertem Display/Web teilweise statisch reserviert. Die Profile messen deshalb das Abschalten der Initialisierung und Laufzeitressourcen, nicht das vollständige Entfernen dieser Komponenten aus dem Programm. Konfigurationskopien können der Entkopplung nebenläufiger Aufgaben dienen; eine Reduktion müsste ihre Laufzeitkonsistenz erhalten.

## Sprach- und Transportzähler

Je Lauf **180 Sekunden Referenzsignal**, Vollduplex, reale Hetzner-Pilotzentrale, Büro-WLAN; Fahrkorb und Zentrale bleiben an demselben Büro-AP. Der Service-AP hat keine Testclients. Gleiche Firmware, Stackgrößen, Medienpuffer und Status-Abfragefrequenz in allen Profilen. Während der Referenzsequenz erfolgt kein Web-Polling. Zähler beziehen sich auf das Referenzfenster einschließlich kurzer gleicher Vor-/Nachläufe.

| Profil | RTP verloren / verspätet | RTP-Pufferverwerfungen | Mikrofon-Unterläufe / Verwerfungen an Zentrale | Fahrkorb-Unterläufe / Verwerfungen | Abgewiesene Audio-Sendungen an Station | Fehlreservierungen |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 0 / 0 | 0 | 0 / 0 | 1 / 0 | 2 | 2 |
| Ohne Display/AP, mit Web | 44 / 14 | 3 | 6 / 1 | 15 / 6 | 16 | 0 |
| Ohne Display, mit AP/Web | 0 / 0 | 0 | 0 / 0 | 0 / 0 | 0 | 0 |
| Ohne Display/AP/Web | 82 / 10 | 8 | 3 / 0 | 11 / 12 | 25 | 0 |
| Standard, Wiederholung | 0 / 0 | 0 | 0 / 0 | 2 / 0 | 4 | 6 |

Verlorene und verspätete Frames können sich überschneiden und dürfen nicht addiert werden. Pufferverwerfungen und Unterläufe verschiedener Stufen sind ebenfalls keine unabhängigen Paketverluste oder direkt addierbaren akustischen Ausfallzeiten. Die Zähler ersetzen keinen vollständigen Funk-IP-Mitschnitt. Abgewiesene UDP-Audio-Sendungen sind von einer fehlgeschlagenen dynamischen Reservierung zu unterscheiden; letztere ist nur eine mögliche Ursache.

Die Stations-Sendefehler betreffen hier **Zentrale → Fahrkorb über lokale UDP-Sockets im Büro-WLAN**, nicht HTTPS und nicht den Versand zur Hetzner-Notrufzentrale. Die Mikrofon-FIFO-Zähler der Zentrale betreffen den Empfang **Fahrkorb → Zentrale**. Die RTP-Verlust-/Verspätungszähler stammen aus dem externen Audioempfang **Hetzner → Zentrale**. Der Service-AP ist bei diesen Versuchen lediglich zusätzlich aktiv; kein Fahrkorb-Testclient ist dort angemeldet.

Die gesicherten Serverbelege enthalten pro Versuch 9.000 Referenzframes und null Timingfehler der Testquelle. Am RTP-Testpeer wurden im aufgezeichneten Rückstrom keine Sequenzlücken festgestellt. Das ist keine Aussage über jeden einzelnen Abschnitt vor diesem Testpeer und ersetzt insbesondere keinen Funkmitschnitt zwischen Zentrale und Fahrkorb.

Die Empfänger-Übergabepuffer und die Mikrofon-Sendeseite des Fahrkorbs werden zusätzlich in den Rohdaten geführt. Diese Auswertung beurteilt Speicher- und Transportzähler; sie behauptet keine bestandene akustische Qualitätsfreigabe. Die Referenzaufnahmen sind für eine gesonderte Auswertung erhalten.

## Aufrufstellen der fehlgeschlagenen Reservierungen

- voice-0-standard: Aufgabe `loopTask`, 860 Byte, Fähigkeiten `0x80c`, Core 1, 2 Ereignisse; ISR=False.

- voice-4-standard_repeat: Aufgabe `tiT`, 190 Byte, Fähigkeiten `0x80c`, Core 0, 2 Ereignisse; ISR=False.

- voice-4-standard_repeat: Aufgabe `loopTask`, 860 Byte, Fähigkeiten `0x80c`, Core 1, 4 Ereignisse; ISR=False.

Die bereits im ersten Standardlauf gemessene 860-Byte-Anforderung mit `0x80c` verlangt **internen, byteweise nutzbaren, DMA-fähigen Speicher**. Die genaue offene SDK-Aufrufstelle ist `esp_coex_common_malloc_internal_wrapper()` in `components/esp_coex/esp32s3/esp_coex_adapter.c:129`, aufgerufen über `esf_buf_alloc_dynamic → esf_buf_alloc → ieee80211_alloc_tx_buf → ieee80211_output_do → esp_wifi_internal_tx`. Der Aufruf erfolgt im Kontext von `loopTask`, nicht als eigene Decoder-Reservierung. Der WLAN-Treiber enthält an diesen Stellen keine Quellzeileninformationen; die genaue PC-Adresse ist dennoch erhalten.

Die Aufzeichnung ist auf 14 Stackframes begrenzt. Die erste gemessene Kette endet in lwIP vor dem höheren Anwendungsaufrufer. Die zusätzlichen Stations-Sendezähler zeigen im ersten Standardlauf gleichzeitig zwei abgewiesene Audio-Sendungen. Weitere Sendefehler ohne Heap-Fehleraufzeichnung dürfen daraus nicht ebenfalls als dynamischer SRAM-Mangel eingeordnet werden. Der konkrete UDP-/Treiber-Fehlercode solcher weiteren Ablehnungen wird von der bisherigen Stationsstatistik nicht gespeichert.

In der Standard-Wiederholung kamen **zwei 190-Byte-Anforderungen aus `tiT`**, dem TCP/IP-Task, hinzu. Auch sie verlangen `0x80c` und führen zu derselben offenen SDK-Allokationsstelle für WLAN-Sendepuffer. Der konkrete Zielverkehr dieser kleinen Anforderungen ist aus den begrenzten Aufrufketten allein nicht bestimmbar. Die sechs Fehlreservierungen dieser Wiederholung dürfen daher nicht mit ihren vier abgewiesenen Stations-Audiosendungen gleichgesetzt werden.

Alle Adressen wurden gegen die exakte ELF-Datei dekodiert, deren voller SHA-256 im fertig übertragenen und zurückgelesenen BIN enthalten ist. Ausführliche Ketten und Zeitstempel: [Fehler-CSV](../tmp/service_web23/sram78/allocation-failures.csv). Der absichtlich unmögliche 1-MiB-Selbsttest steht separat in den Daten und zählt nicht als Fehler der späteren Sprachläufe.

## Korrektur und Prüfung der Diagnose

Die zusätzliche dynamische SDK-Verfolgung führte bei WLAN-Start/-Moduswechseln über einen wartenden Mutex zu Watchdog-Abbrüchen. Der Diagnosebuild behält nur die SDK-Eigentümermarkierung pro Speicherblock und liest diese später mit der älteren Heap-Walk-Schnittstelle aus. Drei Linker-Wrappers lassen die zusätzlich gepflegten dynamischen Task-/Heap-/Allokationslisten aus. Die blockierenden Originalfunktionen und ungenutzten neuen Statistik-APIs sind nach Prüfung des fertigen ELF nicht eingebunden. Die normalen Speicheroperationen, Blockmarkierungen und Heap-Locks bleiben im SDK.

Zusätzlich wurden die Eigentümerpräfix-Offsets für die Stackzuordnung korrigiert und die Summen vor jeder Aufnahme gelöscht. Alle erfassten Aufgaben-Stacks konnten zugeordnet werden, keine Ersteller-/Blockliste wurde abgeschnitten. Der Diagnoseeinfluss ist nicht null: unter anderem ein vier Byte großes Eigentümerpräfix pro Block, 2.176 Byte feste Aufrufkettengruppen plus Verwaltungsfelder im internen RAM sowie eine 54.196-Byte-Aufnahme im PSRAM. Eine Diagnoseausgabe reserviert ihren größeren Textpuffer ausdrücklich im PSRAM. Die Messwerte stammen aus diesem instrumentierten Build, nicht aus einem unveränderten Produktionsbuild.

Die Web-Schutzschwellen wurden beibehalten. Im Standard wurde beim Startseitenabruf eine Speicher-Schutzantwort HTTP 503 beobachtet; Status blieb lesbar. Das ist bei der Beurteilung der Diagnosebelastung und der knappen Standardreserve zu berücksichtigen. Alle drei aufwendigen Diagnose-/Profilbefehle wurden während jedes Testgesprächs nachweislich abgewiesen, ohne dessen Medien-Epoche zu ändern. Keine dieser Betriebsarten deaktiviert den Notruf.

## Abschlusszustand und Grenzen

Originale Gerätekonfigurationen beider Geräte wiederhergestellt, Standardprofil aktiv: Display, Service-AP und Web-UI an. Fahrkorb online, Hetzner-Sprachprofil bereit, kein Testgespräch aktiv. Abschließender Typ-3-Prüfruf im ersten Versuch quittiert, serverseitig gespeichert und regulär beendet; keine Operatoralarmierung. Eigener Pilot-Testendpunkt und Hilfsprozesse entfernt, Serverbelege heruntergeladen und über vollständige Prüfsummen geprüft.

Die Messung verwendet WLAN und den vorhandenen Internetzugang, kein echtes SPE oder produktives 4G. Ein dreiminütiger Profilvergleich plus Wiederholung ersetzt keine Langzeitfreigabe. Speicherentlastung und die Zuordnung der Reservierungsfehler sind damit belegt; vollständige Fehlerfreiheit der Sprache ist daraus nicht abzuleiten.

## Technische Bewertung

**Die Gesprächsverbindungen bleiben bestehen, aber die Sprachübertragung ist in der geprüften Konfiguration noch nicht durchgehend zuverlässig. Eine Freigabe für den vorgesehenen Notrufbetrieb ist mit diesen Ergebnissen noch nicht begründet.** „Durchschnittliche Sprachqualität“ wäre ohne gesonderte akustische Bewertung und definierte Grenzwerte keine präzise Einstufung.

Das belegt keine grundsätzliche Untauglichkeit von UDP oder eine Beschränkung auf Hobby-Anwendungen. RTP läuft üblicherweise über UDP und bietet allein keine Garantie rechtzeitiger Zustellung; die konkrete Netzwerk- und Geräteimplementierung muss die erforderlichen Reserven und das Zeitverhalten gewährleisten. [RFC 3550](https://www.rfc-editor.org/rfc/rfc3550.html).

Der Display-Verzicht bringt den größten gemessenen SRAM-Gewinn und beseitigte die beobachteten Fehlreservierungen in den drei entsprechenden Läufen. Das zusätzliche Abschalten des Service-AP sparte weiteren Speicher, führte in diesem kurzen Vergleich aber nicht zu besserer Sprache. Das Profil ohne Display mit AP/Web war als einzelner dreiminütiger Lauf fehlerfrei. Daraus folgt noch keine allgemeine Rangfolge der Funkqualität; für eine belastbare Ursachenentscheidung wären längere wiederholte Vergleiche und die konkreten UDP-/Treiber-Fehlercodes der verbleibenden Sendungen nötig.

Die belegten Reservierungsfehler entstehen auf der **Zentrale**. Fahrkorb-Unterläufe können Folgen ihrer verspäteten oder fehlenden Zustellung sein und beweisen allein keinen eigenständigen Fahrkorb-Firmwarefehler. Zusätzliche lokale Sendefehler ohne Heap-Fehler und externe RTP-Störungen bleiben noch nicht vollständig zugeordnet. Damit ist die Zentrale ein belegter Schwerpunkt, aber weder jede Störung vollständig lokalisiert noch ihre grundsätzliche Untauglichkeit bewiesen.

Ein Raspberry Pi 3 Model B bietet 1 GB RAM und damit erheblich mehr Arbeitsspeicherreserve; der Pi 3 B+ ebenfalls, zusätzlich mit 2,4-/5-GHz-WLAN. [Pi 3 B](https://www.raspberrypi.com/products/raspberry-pi-3-model-b/), [Pi 3 B+](https://www.raspberrypi.com/products/raspberry-pi-3-model-b-plus/). Das macht Linux zu einem sinnvollen Gegenversuch für den nachgewiesenen Speicherengpass, garantiert aber keine störungsfreie Funk- oder Internetstrecke. Ein Vergleich müsste Fahrkorb, WLAN-Zugang, Gegenstelle und Referenzlast beibehalten; eine Übertragung der Firmware wäre ein gesonderter Arbeitsschritt. Im vorliegenden Auftrag wurde keine Pi-Portierung durchgeführt.
