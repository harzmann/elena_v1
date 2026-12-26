# Pi87: Empfangsreihenfolge und Mikrofon-Pufferreserve

Die reproduzierten Sequenzablehnungen und die Mikrofon-Pufferlücken treten in den abgeschlossenen Nachtests nicht mehr auf. Der WLAN-Sprachweg bleibt wegen 21 verspätungsbedingter RTP-Wiedergabeverluste und 31 Fahrkorb-Unterläufe weiterhin nicht vollständig lückenfrei. Nach Korrektur: **30 Minuten LAN mit 16 Frames Reserve**, **120 Minuten WLAN mit abschließend 18 Frames Reserve** sowie **fünf Minuten LAN mit dem abschließenden Stand**, jeweils mit 300-s-Referenzfenstern und echtem Vollduplex-Sprachdatenverkehr über die Hetzner-Pilotzentrale. Im WLAN-Nachtest bleiben die unten ausgewiesenen Fehler bestehen. Dies ist ein digitaler Belastungsnachweis, keine akustische oder Serienfreigabe.

| Messwert | Vorher WLAN, 120 min | Vorher LAN, 120 min | Korrigiert LAN, 30 min | Abschließend WLAN, 120 min | Abschließend LAN, 5 min |
|---|---:|---:|---:|---:|---:|
| Lokale Sequenzablehnungen | 0 | 183 | 0 | 0 | 0 |
| Lokale Vorwärts-Sequenzlücken | 0 | 184 | 0 | 3 | 1 |
| Leere Mikrofon-Puffer am Pi | 135 | 136 | 0 | 0 | 0 |
| Mikrofon-Pufferüberläufe am Pi | 31 | 0 | 0 | 0 | 0 |
| RTP für Wiedergabe vermisst | 948 | 0 | 0 | 21 | 0 |
| RTP verspätet verworfen | 644 | 0 | 0 | 21 | 0 |
| RTP-Pufferüberläufe | 48 | 0 | 0 | 0 | 0 |
| Wiedergabeunterläufe im Fahrkorb | 83 | 5 | 0 | 31 | 0 |
| Wiedergabeverwerfungen im Fahrkorb | 18 | 0 | 0 | 3 | 0 |
| Lokale Sendefehler am Pi | 0 | 0 | 0 | 0 | 0 |
| Verpasste 20-ms-Medientermine | 0 | 0 | 0 | 0 | 0 |
| Linux-UDP-Empfangspufferfehler | 0 | 0 | 0 | 0 | 0 |

Die unterschiedlich langen LAN-Nachtests sind ausdrücklich keine direkte Gleichsetzung von Fehlerquoten. RTP-Wiedergabeverluste, verspätete Frames und Überläufe überschneiden sich; ihre Summe ist keine physische Paketverlustzahl. Eine Mikrofon-Pufferlücke betrifft Fahrkorb → Pi → Hetzner; ein Fahrkorb-Wiedergabeunterlauf die Gegenrichtung. Beide können hörbare Stille erzeugen. Fortlaufende ausgehende RTP-Sequenzen allein schließen eingefügte Stille nicht aus.

## Ursache der Sequenzablehnungen

Die alten 183 Ablehnungen waren nicht einzeln mit Kernel- und Anwendungszeitstempeln instrumentiert. Die gleiche Fehlerklasse wurde daher unter unveränderten Sprachformaten gezielt reproduziert. Empfangsreserve zunächst unverändert, optionale Sortierung durchgehend deaktiviert:

| Gegenprobe | Dauer | Empfangs-CPU-Einstellung | Sequenzablehnungen | Mikrofon-Unterläufe |
|---|---:|---|---:|---:|
| Ausgangszustand | 10 min | RPS aus | 22 | 15 |
| Empfang auf CPU 2 | 10 min | RPS-Maske 4 | 0 | 1 |
| Einstellung zurückgenommen | 5 min | RPS aus | 6 | 3 |
| Korrektur wieder aktiviert | 5 min | RPS-Maske 4 | 0 | 1 |

Bei **28/28** reproduzierten Ablehnungen stimmen die Kernel-Zeitstempel exakt mit dem unabhängigen Header-Mitschnitt überein. Die später von der Anwendung abgelehnten älteren Sequenzen hatten jeweils einen früheren Kernel-Empfangszeitstempel als die vorher übergebene neuere Sequenz. Damit liegt die beobachtete Umordnung nach diesem Zeitstempel im Linux-Empfangspfad. In 22 Fällen war auch die Ausgabereihenfolge des Paketmitschnitts noch korrekt. Keine IP-Fragmentierung beobachtet. Dies belegt die reproduzierte Fehlerklasse, nicht nachträglich jeden historischen Einzelfall der 183 Ablehnungen.

Die Korrektur bündelt die Protokoll-Empfangsverarbeitung mittels RPS auf CPU 2. Systemd-Vorbereitung, begrenzte Wiederholungen und NetworkManager-Dispatcher erhalten die Einstellung nach Neustart und Netzwechsel. Änderungen werden bei laufendem oder anstehendem Gespräch zurückgestellt; der Dienststart bleibt bei einem Einrichtungsfehler möglich. Der Schutz wurde während eines tatsächlichen Testgesprächs geprüft: keine Netzänderung, gleiche Medienepoch. Linux beschreibt RPS und die CPU-Zuordnung in seiner [Netzwerkdokumentation](https://docs.kernel.org/networking/scaling.html).

Keine Anwendungs-Sortierung, keine gelockerten Authentifizierungs-, Sitzungs-, Boot- oder Replayprüfungen. Der Fahrkorb bleibt bei Firmware 0.11.22; RTC und SD unverändert.

## Ursache und Korrektur der Mikrofon-Pufferlücken

Nach Beseitigung der Sequenzablehnungen blieb in der Gegenprobe ein Mikrofon-Unterlauf bei einer **190,92-ms-Ankunftspause** am Pi-Kernel. Die bisherige Reserve von neun 20-ms-Frames reicht für eine solche Pause nicht zuverlässig. Das ist von der nachgelagerten Empfangsumordnung zu unterscheiden. Ein Zeitstempel am Pi trennt allein Fahrkorb-Produktion, Funk/AP und Empfang vor dem Zeitstempel nicht vollständig.

Der Mikrofon-Eingangspuffer fasst jetzt 32 statt 16 Frames. Im Vollduplexbetrieb wird vor der ersten Entnahme eine Reserve von abschließend 18 Frames aufgebaut, mit einer Wartegrenze von etwa 340 ms nach dem ersten Frame zuzüglich der 20-ms-Taktquantisierung. Erste bereits empfangene Frames bleiben erhalten; Stale-Grenze und Kapazität bleiben begrenzt. **Die zusätzliche Reserve erhöht die lokale Mikrofon-Übertragungslatenz um ungefähr 180 ms.** Der Verbindungsaufbau/P100 wartet nicht auf diese Reserve. Halbduplex erhält keine zusätzliche Host-Startwartezeit. Reale Unterläufe werden weiter gezählt; die Zähler wurden nicht unterdrückt.

Keine über 150 ms lange Fahrkorb-Ankunftspause mit vollständig abgedecktem unabhängigen LAN-Prüfstrom aufgezeichnet; damit keine zusätzliche Trennung von AP/Fahrkorb und NIC vor dem Kernel-Zeitstempel aus dieser Probe.

Eine Zwischenmessung mit 16 Frames Reserve wurde nach zwölf vollständigen 300-s-Fenstern und einem kurzen Teilfenster kontrolliert beendet: eine Mikrofonlücke bei einer 287,51-ms-Kernel-Ankunftspause, ohne zugehörige lokale Sequenzlücke und bei regelmäßiger Pi-Ausgabe. Vor und nach dem Ereignis lag der Puffer bei 15 Frames; die tatsächlich nutzbare Reserve variiert mit der 32-ms-Erfassung und 20-ms-Ausgabe. Es wurde deshalb ein Sicherheitsabstand von zwei weiteren Frames ergänzt. Die 18-Frame-Reserve wird im neuen vollständigen Lauf geprüft, der Zwischenstand nicht als abgeschlossener Zweistundenlauf gewertet. Ein deterministischer Offline-Vergleich mit gleicher 32-ms-Erfassungsfolge und einer effektiven 320-ms-Ankunftspause reproduziert bei 16 Frames Reserve einen Unterlauf, bei 18 Frames keinen. In beiden Fällen bleibt die Folge der entnommenen Originalframes erhalten; der abschließende Stand hält den ersten Frame zurück, statt den Satzanfang aus dem Puffer zu entfernen. Der native Startzustand ist in diesem isolierten Host-Puffertest als bereit modelliert; dies ist keine künstliche Verzögerung des laufenden Funknetzes. [Replay-Beleg](../tmp/service_web23/pi87/phase-margin-replay.json). Beliebig lange Funkunterbrechungen bleiben mit einer endlichen Reserve nicht überbrückbar.

## Verbleibende WLAN-Wiedergabestörungen

Der WLAN-Nachtest ist nicht vollständig lückenfrei, wenn die Tabelle RTP- oder Fahrkorb-Wiedergabefehler ausweist. Diese werden von den gezielt korrigierten Mikrofon-Unterläufen und Sequenzablehnungen getrennt bewertet. Der externe RTP-Puffer bleibt unverändert bei 16 Plätzen und neun Frames Anlaufreserve.

Ein ausgewertetes Ereignis mit sieben verspäteten RTP-Frames enthielt externe Kernel-Ankunftspausen von etwa 158 und 152 ms. Auch die unabhängigen kleinen PC→AP→Pi-Probedatagramme zeigten dort bis zu etwa 238 ms zusätzliche Laufzeit gegenüber ihrer nahen Basislaufzeit, bereits vor dem Pi-Kernel-Empfangszeitstempel. In dieser Probe lagen Kernel→Anwendung-Laufzeiten im Median bei 0,37 ms, im 99. Perzentil bei 2,31 ms und maximal bei 37,55 ms. Die Probe empfang 44493/44493 Pakete ohne Umordnung oder Capture-Drops. Vollständigkeit schließt zeitkritische Zustellungslücken nicht aus; eigene Sendepausen des Probenkoordinators werden separat betrachtet.

In einem zweiten Ereignis mit sechs verspäteten RTP-Frames blieb die unabhängige ICMP-Laufzeit zum drahtgebundenen Büro-Gateway bei höchstens 2 ms, während Pi-WLAN bis 108 ms und Fahrkorb-WLAN bis 256 ms sowie einzelne unbeantwortete ICMP-Anfragen zeigten. Das stützt eine gemeinsame lokale WLAN/AP-/Funkstörung und spricht gegen ausschließlich Pi-interne Anwendungsverarbeitung oder ausschließlich Hetzner/Internet als Ursache dieses Ereignisses. ICMP ist ein Diagnosehinweis, kein garantierter Sprachpfad und keine exakte Einwegmessung. AP, Funkmedium und frühe WLAN-Treiberverarbeitung lassen sich ohne zusätzlichen Mitschnitt auf der Funk-/AP-Seite nicht restlos voneinander trennen.

Beim ersten einzelnen Fahrkorb-Unterlauf blieb die Pi-Audioausgabe im korrelierten Headerintervall ohne Pause über 40 ms. Der Fahrkorb-Ring zeigte eine Ankunftspause von 117 ms bei nur einem verbliebenen Frame, danach einen leeren Puffer und eine weitere längere Ankunftspause. Keine zugehörigen I2S-Fehler, Empfangsqueue-Überläufe oder Audio-Sequenzverwerfungen. Damit ist eine Störung der lokalen Zustellung/Ankunftsreserve gestützt; der spezifische frühe Fahrkorb-WLAN-Empfang ist noch nicht separat instrumentiert. Die Fahrkorb-Anlaufreserve wurde in diesem Vergleich nicht verändert.

Die unabhängige UDP-Probe lief nur etwa in den ersten 30 Minuten, die drei ICMP-Pfade ungefähr von Minute 25 bis 55. Sie erzeugen zusätzliche geringe Diagnoselast; die spätere Messzeit läuft ohne diese Proben. Der Büro-Fremdverkehr war nicht kontrolliert. Einzelbelege: [unabhängiger Empfang](../tmp/service_web23/pi87-wlan/independent-flow-correlation.json), [RTP/ICMP](../tmp/service_web23/pi87-wlan/rtp-icmp-correlation.json), [Fahrkorb-Ereignisring](../tmp/service_web23/pi87-wlan/cabin-empty-ring-earlier.json).

## Nachtests und Betriebsstand

LAN-Nachtest: 6 Fenster, 1800 s Referenz, 90000 Quellframes. WLAN-Nachtest: 24 Fenster, 7200 s, 360000 Quellframes. Quellindexfolgen in allen Fenstern vollständig; ausgehende RTP-Sequenzlücken am Software-Empfänger LAN **0**, WLAN **0**. Größte eigene Sendepause der Testquelle LAN 66.66 ms, WLAN 87.19 ms. Pi-Prozess im WLAN 24.64–24.66 MiB RSS, mindestens 787.96 MiB System-RAM verfügbar. Das sind Linux-Speicherwerte und kein ESP32-SRAM-Nachweis. Keine unerwarteten Geräte-Neustarts: LAN True, WLAN True. Kleinste tatsächlich erreichte Mikrofon-Anlaufbelegung im WLAN 17 Frames, zeitbegrenzte Starts 6, längste gemessene Anlaufwartezeit 359000 µs. Medienepoch stabil: LAN True, WLAN True.

Auch der abschließende Stand 0.1.5 wurde nach einem tatsächlichen Pi-Neustart und Fahrkorb-Neustart im Leerlauf auf Bereitschaft und private P100-Kontrollrufe geprüft. Der Bootkennungswechsel und die gesunkene Fahrkorb-Uptime sind separat belegt. Abschließender Kontrollruf: **erfolgreich, 1 Anlauf/Anläufe**.

Pi-Erster LAN-Nachtest mit Laufzeit 0.1.3 und 16 Frames Mikrofonreserve, abschließender WLAN- und kurzer LAN-Nachtest mit 0.1.5 und 18 Frames Reserve. Die Reserven unterscheiden sich ausdrücklich; dies ist eine Prüfung der Korrekturen und kein isolierter LAN/WLAN-Gleichheitstest. Zusätzlich wurde die begrenzte Unix-Diagnoseantwort von 16 auf 64 KiB erweitert. Linux-Prüfsuite für den abschließenden Stand: 86 Tests; fertige ARMv7-Bibliotheken, Quell- und vollständige übertragene Dateiprüfsummen vor Aktivierung und nach Installation geprüft. Keine Veröffentlichung und kein Git-Commit.

Codec lokal PCM 16 kHz/16 Bit/Mono, 256 kbit/s je Richtung; extern PCMA 64 kbit/s über verifizierte WSS/TCP-Verbindung. Gleicher produktiver Pilot-Backendstand und begrenzte Testgegenstelle. Fahrkorb durchgehend am Büro-WLAN; im WLAN-Nachtest auch Pi am Büro-WLAN. Service-AP und Display aus, Web aktiv, Simulator aus. Jede WLAN-Routenprobe und die während der Messfenster mitgeschnittenen Sprachpakete müssen wlan0 ausweisen; der angeschlossene LAN-Rettungszugang zählt nicht als Sprachroute.

Header-Mitschnitte nach Ende übertragen und gegen vollständige Geräte-SHA256 geprüft. Capture-Drops LAN 0, WLAN 0; Zeitmaxima nur bei ausgeglichener beobachteter Sequenzabdeckung verwenden. Private Testgegenstelle anschließend entfernt, Archiv und Einzeldateien geprüft, normale Gesprächsrichtlinie wiederhergestellt.

## Einordnung des abschließenden Mitschnitts und des Ethernet-Zählers

Die vollständige WLAN-Aufzeichnung enthält 1698378 ausgewählte Headerdatensätze bei null Capture-Drops. Alle ausgewerteten lokalen und externen Pakete innerhalb sämtlicher Messfenster liefen über wlan0. Unter ausgeglichener beobachteter Sequenzabdeckung betrug die größte Audio-Ankunftspause am Pi **306.54 ms**, die größte Pi-Audioausgabepause **33.34 ms**. Die beiden Fenster endurance_02 und endurance_18 mit einer beziehungsweise zwei unbeantworteten Vorwärtssequenzlücken werden für Ankunftszeit-Maxima vorsichtig ausgeschlossen, nicht für die Anwendungszähler. Der Fahrkorb protokolliert eine maximale Ankunftspause von rund 267 ms, während seine I2S-/Codec-Taktung bei maximal rund 21 ms blieb. Der AF_PACKET-Ausgabezeitstempel liegt vor Teilen des Treiber-/Funkwegs und beweist nicht den tatsächlichen Sendezeitpunkt auf dem Funkmedium. Pi-WLAN-Treiber/Sendequeue, AP/Funk und früher Fahrkorb-Empfang sind damit noch nicht einzeln getrennt.

Die abschließenden fünf Minuten LAN enthalten eine lokale Protokoll-Sequenzlücke, aber keine Sequenzablehnung und keine gezählten Sprachpuffer- oder RTP-Fehler. Im allgemeinen Ethernet-Zähler stehen zusätzlich 321 rx_dropped. Das ist keine Zahl von 321 nachgewiesenen Sprachpaketverlusten. Softnet-/UDP-Puffer-, CRC-, FIFO- und physische Empfangsfehler waren unauffällig. In einer 12-s-Kontrollprobe ohne Paketbeobachter stieg rx_dropped um zwölf, mit beobachtendem AF_PACKET-Socket in den folgenden zwölf Sekunden um null; dort wurden neben IPv4/ARP sechs Frames mit Ethernet-Typ 0x88e1 und sechs mit 0x8912 sowie ein weiterer Längenwert gezählt. Das stützt die Zuordnung zu nicht von der normalen Protokollverarbeitung übernommenen LAN-Rahmen und erklärt zugleich einen Beobachtereinfluss auf den allgemeinen Zähler. Nicht jeder der früheren 321 Frames ist damit einzeln klassifiziert. Die eine lokale Protokoll-Sequenzlücke bleibt unabhängig davon ein eigener Befund. [Kontrollbeleg](../tmp/service_web23/pi87/ethernet-drop-attribution.json).

## Bedeutung für WLAN und später 4G

Der WLAN-Weg Hetzner ↔ Pi ist als Belastung mit schwankenden Laufzeiten sinnvoll und wurde deshalb erneut zwei Stunden geprüft. 4G hat andere Schwankungen, Verluste und Wiederanläufe; ein gutes WLAN-Ergebnis garantiert dessen Verhalten nicht. Der Test enthält zusätzlich den lokalen WLAN-Weg zum Fahrkorb und trennt daher nicht alle später durch SPE ersetzten Funkanteile. Die LAN-Gegenprobe diente der Ursachenklärung im Pi, nicht der Festlegung einer LAN-Serienarchitektur.

Die alten WLAN-Werte stammen aus einem zeitlich früheren Lauf mit nicht kontrolliertem Büroverkehr. Dort wurde die Speicherung abgeschlossener Testspuren erst nach acht Fenstern begrenzt; im neuen Lauf durchgehend. Die letzten 80 Minuten des alten WLAN-Laufs hatten 108 RTP-Wiedergabeverluste, 71 verspätete Frames, fünf RTP-Überläufe, 101 leere Mikrofonpuffer und 47 Fahrkorb-Unterläufe. Deshalb ist auch eine deutliche Verbesserung kein isolierter Nachweis, dass jede ältere WLAN-Störung dieselbe Ursache hatte.

Ohne Headset bleiben Lautsprecher, Mikrofon, Echo, hörbare Verständlichkeit, tatsächliche Gesamtlatenz und abgeschnittene Satzanfänge akustisch ungeprüft. Für diesen Abschluss wird wieder eine gleichzeitige Wiedergabe und Aufnahme an beiden Enden benötigt.

Nachweise: [Vergleich](../tmp/service_web23/pi87/comparison.csv), [LAN-Nachtest](../tmp/service_web23/pi87-long/summary.json), [WLAN-Nachtest](../tmp/service_web23/pi87-wlan18/summary.json), [Kernel/Anwendung](../tmp/service_web23/pi87/crosslayer-evidence.json), [LAN-Header](../tmp/service_web23/pi87-long/header-summary.json), [WLAN-Header](../tmp/service_web23/pi87-wlan18/header-summary.json), [Neustarts](../tmp/service_web23/pi87-restart18/restart-checks.json).

Abschlusszustand: [betriebsbereite Pi-Zentrale und vollständige Dateiprüfung](../tmp/service_web23/pi87/final-state.json).
