# Pi-Zentrale: zweistündige Sprach-Dauermessung

Der digitale Transport-Dauerlauf ist vollständig: **24 Duplex-Gespräche mit je 300 Sekunden Messzeit, insgesamt 120 Minuten Sprachdatenverkehr**. Das Ziel einer lückenlosen Sprachwiedergabe wurde nicht erreicht. Kontrollruf anschließend: erfolgreich, P100-Anläufe: 1. Die akustische Referenzzuordnung ist wegen eines späteren Nullsignals im PC-Aufnahmeweg nur teilweise auswertbar.

Pi 3 B, laufende Zentrale Pi3-Central-0.1.1, Fahrkorb 0.11.22. Beide am Büro-WLAN; Pi ohne Service-AP und Display, Web-UI aktiv, Simulator deaktiviert. Lokal PCM16k/16bit/mono mit 256 kbit/s je Richtung; extern PCMA64k über den verifizierten WSS-Kanal der Hetzner-Pilotzentrale. Private Software-Gegenstelle `bench26`, kein öffentlicher Telefonanruf. Firmware und produktive Sprachverarbeitung blieben unverändert.

| Messwert | Gesamtergebnis |
|---|---:|
| RTP bei Wiedergabe vermisst | 948 |
| RTP verspätet verworfen | 644 |
| RTP-Pufferüberläufe / Resynchronisationen | 48 / 80 |
| Leere Mikrofon-Puffer am Pi | 135 |
| Wiedergabeunterläufe im Fahrkorb | 83 |
| Mikrofon-Pufferüberläufe am Pi / Wiedergabeverwerfungen Fahrkorb | 31 / 18 |
| Veraltete Mikrofonframes am Pi | 0 |
| Lokale Sendefehler Pi / Audio-Sendeablehnungen Fahrkorb | 0 / 0 |
| Lokale Protokoll-Sequenzlücken am Pi | 0 |
| Verpasste 20-ms-Medientermine am Pi | 0 |
| Linux UDP-Empfangs-/Sendepufferfehler | 0 / 0 |
| I2S-Fehler Fahrkorb RX / TX | 0 / 0 |
| PC-Audio-Capture-Statusmeldungen | 0 |

`rtp_lost`, `rtp_late` und Pufferüberläufe sind unterschiedliche, teils überlappende Ereignisse. Ihre Summe ist keine Zahl physisch verlorener Netzwerkpakete. Ein Pufferüberlauf kann mehrere Frames verwerfen. Ein lückenloser ausgehender RTP-Sequenzzähler schließt eingefügte Stille bei leerem Mikrofon-Puffer nicht aus. Die Zählerintervalle enthalten kurze Vor- und Nachläufe des 300-s-Referenzsignals.

Der Pi-Prozess benötigte 23.26–23.28 MiB RSS; mindestens 781.70 MiB System-RAM waren verfügbar. Dies sind Linux-Speicherwerte und keine ESP32-internen SRAM-/DMA-Messungen. Geräte-Uptime über alle gewerteten Fenster monoton: Pi **ja**, Fahrkorb **ja**. Medienepoch innerhalb aller Fenster stabil: **ja**.

Die verbleibenden Fehler sind zeitlich eingegrenzt:

1. **Lokale Strecke vor der Pi-Empfangsverarbeitung:** UDP-Audio-Ankunftspausen am Kernel bis 369.1 ms. Die Pakete fehlen zu diesem Zeitpunkt bereits vor der Python-/Codec-Verarbeitung. Der genaue Anteil von Fahrkorb-WLAN-Stack, Funkstrecke, Büro-AP und Pi-Treiber ist damit noch nicht einzeln getrennt.
2. **Lokale Gegenrichtung:** Größte erfasste Audio-Sendepause am Pi 34.1 ms; Unterläufe im Fahrkorb sind separat erfasst. Erfolgreiches Einreihen zum Versand beweist keine rechtzeitige Zustellung.
3. **Server- und Transportpfad:** RTP-Ankunft am Hetzner-Relay, Übergabe zum Web-Proxy und äußerer TCP-Anschluss sind getrennt aufgezeichnet. Gleichmäßige Übergabe an den Proxy kann mit stark verzögerter TCP-Zustellung am Pi zusammentreffen. TCP-Wiederholungen und Rückstau sind beobachtet; ein eigenständiger Internet-/DSL-Anteil ist gegenüber dem lokalen WLAN noch nicht vollständig isoliert.
4. **Gemeinsame Pufferstrategie:** Pi und ESP32 verwenden den portierten RTP-Puffer mit 16 Plätzen und neun Frames Vorfüllung. Der Server besitzt eine Medienwarteschlange mit acht Frames und verwirft nach 160 ms veraltete Frames. Diese begrenzten Strategien können auf verspätete Paketgruppen mit Verwerfen, Resynchronisation und Stille reagieren. Mehr Pi-RAM vergrößert diese festgelegten Puffer nicht automatisch.

Die korrigierte Gateway-Auswertung findet 9 der größten Pi-Latenzereignisse mit zeitlich überlappenden schnellen Ethernet-PC-Antworten. Die PC-Uhr wurde nicht verändert; ihr Versatz wurde über gepinntes SSH gemessen und bei der Zuordnung berücksichtigt. ICMP zum Pilotserver lieferte keine auswertbaren Antworten und wird nicht als RTP-Paketverlust gewertet. ICMP ist eine ergänzende Pfadmessung, keine Messung derselben Sprachpakete.

In drei dieser Ereignisse überlappt eine 157–208-ms-Pause der Fahrkorb-UDP-Ankunft mit einer 131–239-ms-Gateway-Antwort am Pi. Gleichzeitig vorhandene Ethernet-PC-Proben sind höchstens 1 ms lang. Die Protokollsequenz läuft dabei fortlaufend weiter; teils fehlen während der Pause auch Kontrollpakete. Das grenzt diese Ereignisse auf einen gemeinsamen Empfangspfad einschließlich Pi-WLAN/Treiber und Büro-AP ein. Eine alleinige Pause der Fahrkorb-Audioerzeugung erklärt die unabhängige Gateway-Verzögerung nicht. Details und Uhrtoleranz stehen in `path-localization.json` und `gateway-timing-summary.json`. Die mittleren Audiokadenzen in den 23 lückenlos aufgezeichneten Fenstern liegen bei rund 50 Hz in beiden Richtungen.

Im passiven WLAN-Ereignismitschnitt wurden keine Kernel-sichtbaren Scans oder Neuverbindungen erfasst; WLAN-Energiesparen war deaktiviert. Der äußere Server-TCP-Mitschnitt zeigt IP-TOS 0 in beiden Richtungen der identifizierten Sprachverbindung; eine durchgängige Netz-Prioritätsmarkierung ist dort nicht nachgewiesen. An Router-, Funk- oder QoS-Einstellungen wurde nichts verändert.

Methodik und Grenzen: Rufaufbaupausen zählen nicht zu den zwei Stunden Nutzsignal. Eine USB-Diagnose-Zeitüberschreitung und eine SMB-Dateisperre unterbrachen den Messablauf; betroffene Teilfenster sind archiviert und wurden neu gemessen. Aktive Checkpoints wurden auf lokale Speicherung umgestellt. Die private Testgegenstelle wurde im Leerlauf auf begrenzte Speicherung abgeschlossener Paketspuren umgestellt, ohne Änderung ihrer Audiotaktung. Ihre bisherigen Spuren sind separat erhalten; Produktionsdienste und Container-Speichergrenzen wurden nicht geändert. Größere Diagnosedownloads erfolgten nur am Anfang; spätere Fenster liefen ohne solche Transfers. Die Pi-Kernel-Zeitspur begann vor dem ersten Gespräch. Die zusätzliche Server-UDP-Aufzeichnung begann vor dem zweiten gewerteten Fenster, die äußere TCP-Aufzeichnung während des zweiten und die Proxy-Aufzeichnung während des vierten. Die Aufzeichnungsabdeckung je Fenster ist gesondert ausgewiesen. Der passive WLAN-Ereignismitschnitt und Gateway-Proben decken den späteren Laufabschnitt ab. Büro-Fremdverkehr war nicht kontrolliert.

Quell-Audioframes vollständig und fortlaufend: **True**, aufgezeichnete Referenzframes insgesamt 360000. Die Testquelle hatte eigene Sendepausen bis 130.6 ms; sie ist deshalb als zusätzlicher Jitteranteil berücksichtigt. Ganze-Sitzung-Clock-Slips der Gegenstelle sind nicht automatisch ausgelassene Frames im Referenzfenster; die Indexfolgen jedes Fensters sind zusätzlich geprüft. Akustische Auswertungen sind separat in `recorded-path-analysis.json` abgelegt; Capture-Statusmeldungen und unsichere Signalzuordnung begrenzen deren Aussage. Die primären Fehlerzähler stammen direkt aus Pi/Fahrkorb und den Paket-Zeitspuren.

Im zwölften Fenster fehlt im niedrig priorisierten Pi-Header-Mitschnitt ein Abschnitt von etwa 1,8 Sekunden: 108 eingehende und 112 ausgehende Protokollaufzeichnungen fehlen dort, während die Anwendung keine eingehenden Sequenzlücken und keinen verpassten Medientermin meldet. Das ist eine Beobachtungslücke des Mitschnitts. Dieses Fenster bleibt für die vollständigen Geräte-/Audiozähler gewertet, wird aber aus Header-Latenzmaxima und Kadenzschätzung herausgenommen. Details: [Pfadlokalisierung](../tmp/service_web23/pi85/path-localization.json). Die Transfer-Prüfsumme bestätigt die Integrität der vorhandenen Aufzeichnung, nicht deren vollständige Paketabdeckung.

Der äußere Server-TCP-Aufzeichner meldet zusätzlich 380 verworfene Capture-Pakete, der Proxy-Aufzeichner 0. Daher werden aus diesen Mitschnitten keine pauschalen physischen Netzwerk-Verlustquoten abgeleitet. Zeitvergleiche identisch zugeordneter vorhandener TCP-Segmente sowie die vollständigen Geräte- und Quellsequenzzähler bleiben die entscheidenden Nachweise.

**Akustische Abdeckung:** In den Fenstern 1–14 sind die Referenzen in beiden Richtungen überwiegend zuverlässig zugeordnet, Fenster 15 ist nur teilweise auswertbar. Ab Fenster 16 ist die PC-Headset-Mikrofonaufnahme vollständig digital null; im 15. Fenster fällt sie bereits während des Signals aus. Statusmeldungen der Audio-API blieben dabei aus. Ein zusätzlicher 32-s-Duplex-Gegentest nach erneutem Öffnen der Audiogeräte liefert erneut eine Nullaufnahme, während seine digitalen RTP-/Unterlaufzähler unauffällig bleiben. Nicht zuordenbare Aufnahmen sind ausdrücklich **nicht** als lückenfrei gewertet; deren Lückenkandidaten sind `null`. Headset-/PC-Aufnahmeweg, Stummschaltung/Ladezustand/DECT-Verbindung und tatsächliche Fahrkorb-Lautsprecherausgabe benötigen einen Vor-Ort-Gegentest. Systemlautstärke und Stummschaltung wurden nicht verändert. [Abdeckung und Gegentest](../tmp/service_web23/pi85/acoustic-assessment.json).

Alle Testeinstellungen wurden zurückgesetzt, die private Gegenstelle und Diagnosecontainer beendet und entfernt. Pi bleibt die aktive Zentrale, ESP32-Zentrale bleibt ausgesteckt. Der komplette Pi-Paketmitschnitt wurde nach dem Transfer gegen die Geräte-Prüfsumme geprüft; das Serverarchiv und seine Dateien wurden ebenfalls vollständig gegen Prüfsummen geprüft.

Die Messung zeigt **keinen Hinweis auf einen Pi-Rechen- oder RAM-Engpass**, beseitigt die Sprachlücken aber nicht. Ein Hardwarewechsel allein ist damit keine belegte Lösung. Die lokale WLAN-/Treiberstrecke und die gemeinsame Behandlung verspäteter Audioframes bleiben die nächsten Ansatzpunkte. Ein Pi-LAN-Gegentest würde den Pi-WLAN-Abschnitt gezielt herausnehmen; SPE und 4G müssen später unter den vorgesehenen Serienbedingungen geprüft werden.

Einzelwerte: [CSV](../tmp/service_web23/pi85/endurance.csv), [Zusammenfassung](../tmp/service_web23/pi85/summary.json), [Header-Zeitspuren](../tmp/service_web23/pi85/header-timing-analysis.json), [TCP-Korrelation](../tmp/service_web23/pi85/tcp-correlation.json), [Gateway-Zuordnung](../tmp/service_web23/pi85/gateway-timing-summary.json). Frühere Kurzvergleiche bleiben in [PI84_COMPARISON.md](PI84_COMPARISON.md) erhalten und sind wegen anderer Messdauer und Funkbedingungen keine randomisierte Rangfolge der Plattformen.


Fortsetzung: Der abgeschlossene LAN-Dauervergleich ist in [PI86_LAN_COMPARISON.md](PI86_LAN_COMPARISON.md) dokumentiert.
