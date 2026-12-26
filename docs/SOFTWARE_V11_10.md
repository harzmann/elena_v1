# ELENA V0.11.10: P100-Bestätigung nach RTP-Sendepausen

## Fehler und Korrektur

Der Fahrkorb war mit der Zentrale verbunden; auch die Internet-Sprachverbindung zu ELENA funktionierte. Beim Notruf empfing ELENA das vollständige P100-Telegramm und bestätigte es. Die Zentrale erkannte den Bestätigungston dennoch nicht und brach den Ruf ab.

Ursache war der RTP-Empfangspuffer: Während einer unterdrückten Sendepause lief seine lokale Wiedergabe weiter. RTP-Sequenznummern zählen tatsächlich gesendete Pakete, nicht die Dauer einer Pause. Die anschließend eintreffenden Bestätigungspakete wurden deshalb dauerhaft als verspätet verworfen. Im Gerätelog erschien `WAIT_ACK`, gefolgt von `call_failed`.

V0.11.10 synchronisiert den Empfangspuffer nach mindestens 160 ms ununterbrochenem Pufferleerlauf mit einem neuen Paket desselben Audiostroms. Duplikate, bereits empfangene Sequenznummern und fremde SSRCs lösen keine Neusynchronisierung aus. Der begrenzte Puffer und die Bestätigungspflicht für den Notruf bleiben erhalten.

Die USB-Diagnose ergänzt `rtp_resyncs` und `rtp_overflow`. Diese Zähler beziehen sich auf den jeweiligen Empfangspuffer und beginnen beim Wechsel der Medienphase erneut. `rtp_lost` kann bei unterdrückter Stille steigen; allein dieser Zähler beweist keinen WLAN-Paketverlust.

Audio- und Paketpuffer im Sprachpfad der Zentrale liegen zusätzlich in festen, ausschließlich von `loopTask` verwendeten Speicherbereichen, damit sie dessen Stack nicht bei jedem Aufruf belasten.

Ein zweiter Fehler betraf den Wechsel in den Sprachbetrieb: Der Zeitstempel zur Altersprüfung wurde vor dem Empfang neuer Fahrkorb-Meldungen erfasst. Eine gerade empfangene Meldung konnte dadurch rechnerisch in der Zukunft liegen; die vorzeichenlose Subtraktion bewertete sie dann als sehr alt. Das führte zu einer fälschlich fehlenden AEC-Freigabe und einem Rufabbruch. Die Zentrale erfasst die Vergleichszeit jetzt nach dem Empfang. Die Überwachung einer tatsächlich ausgefallenen Echo-Unterdrückung bleibt aktiv.

Bei einem lokal veranlassten Rufende nennt `call_end_reason` auf SD den Auslöser, beispielsweise `aec_unavailable`, `media_negotiation_timeout`, `p100_timeout`, `rtp_timeout` oder `station_unavailable`. Die USB-Statusantwort ergänzt für beide Sprechstellen `aec_ready`, `media_ack` und `heartbeat_age_ms`.

Die Medienverarbeitung holt kurze Verzögerungen durch Anzeige oder USB mit höchstens vier Audioframes je Durchlauf nach. Im bestätigten Sprachmodus entfällt die dort unbenutzte P100-Tonerkennung. `media_frames_rendered`, `media_max_work_us` und `media_max_gap_ms` unterstützen die Diagnose des 20-ms-Takts.

Kurze Audio-WebSocket-Frames werden mit ihrem Header in einem einzelnen TLS-Schreibvorgang versandt; TCP-Verzögerungen durch Nagle sind für diese Sprachverbindung ausgeschaltet. Maskierung, Größenbegrenzung und Zertifikatsprüfung bleiben aktiv.

## Wiederanmeldung der Sprechstellen

Nach einem Neustart der Zentrale konnte eine weiter eingeschaltete Sprechstelle eine neue `WELCOME`-Sitzung noch im selben Durchlauf verwerfen: Der Zeitstempel ihrer letzten alten Steuerungsmeldung war bereits abgelaufen. Die Zentrale empfing dann zwar Heartbeats, die Sprechstelle verwarf aber die folgenden Steuerungsmeldungen. Das führte zu „Zentrale fehlt“ oder einer ausbleibenden Sprachfreigabe.

V0.11.10 gewährt einer neu ausgehandelten Sitzung eine Sekunde für den Empfang der ersten authentifizierten Steuerungsmeldung. Die Anzeige behauptet dadurch keine erhaltene Steuerungsmeldung; die normale Fünf-Sekunden-Überwachung bleibt bestehen. Diese Korrektur gilt für Fahrkorb und Maschinenraum.

Neue Sprechstellen melden zusätzlich, ob eine Anforderung noch offen ist. Eine bereits abgeschlossene Anforderung wird beim Neustart der Zentrale als Zählerstand übernommen und löst keinen neuen Notruf aus. Noch offene Anforderungen bleiben während eines Verbindungsabbruchs vorgemerkt. Ältere Sprechstellen behalten ihre bisherige Anforderungssemantik.

## Piktogramm „Notrufzentrale spricht“

Fahrkorb und Maschinenraum zeigen bei empfangenem Leitstellen-Audio einen großen weißen Lautsprecher mit Schallwellen auf blauem Hintergrund und dem Text **NOTRUFZENTRALE SPRICHT**. Bei Vollduplex leuchtet dieses Symbol deshalb nicht allein aufgrund der freigegebenen Sprechrichtung dauerhaft. Im Maschinenraum erscheint es während der Teilnahme an einer Konferenz mit der Notrufzentrale.

Die Zentrale bewertet ausschließlich das von der Notrufzentrale empfangene PCM-Signal vor der lokalen Mischung. Als Aktivitätsgrenze dient ein RMS-Pegel von 250 bei 16-Bit-PCM; nach dem letzten aktiven Audioframe bleibt das Symbol 400 ms sichtbar. Lokales Fahrkorb- oder Maschinenraum-Mikrofon löst es nicht aus. Auch ein empfangener Testton oder ausreichend lautes Hintergrundgeräusch gilt als Audioaktivität. Bei fehlender Verbindung, fehlender Medienfreigabe oder Rufende wird die Anzeige ausgeblendet.

USB meldet den Zustand als `central_speaking`; Sprechstellen ergänzen `request_outstanding`. [Fahrkorb-Vorschau](../output/software_v11_10_callfix/UI/fahrkorb_speaking.png) und [Maschinenraum-Vorschau](../output/software_v11_10_callfix/UI/maschinenraum_speaking.png) wurden aus den tatsächlichen Zeichenfunktionen mit eingespeisten Testzuständen erzeugt.

## ELENA-Server

Die ELENA-Protokollkomponente sendet während der Identifikation und beim Warten auf die Gesprächsannahme kontinuierlich 20-ms-PCMA-Frames. Ohne anstehenden Steuerungston enthalten sie digitale Stille. Das hält den Medienweg auch während einer Gesprächspause aktiv. Die Tonquittierung erfolgt weiterhin ausschließlich nach erfolgreicher Speicherung des P100-Telegramms. Bei Gesprächsannahme wird die Protokoll-Medienverbindung wie bisher durch den Bedienplatz-Sprachweg ersetzt; es findet keine Audioaufzeichnung statt.

## Aktualisierung

1. **ELENA-Konfiguration/ELENA-Konfiguration.exe** aus dem neuen Ordner `output/software_v11_10_callfix` starten. Den zugehörigen Ordner `_internal` vollständig beibehalten. Das Fenster und die Windows-Dateieigenschaften tragen V0.11.10.
2. Im alten Tool zunächst **Trennen** wählen. Im neuen Tool den tatsächlich angeschlossenen COM-Port und die richtige Rolle auswählen: `zentrale`, `fahrkorb` oder `maschinenraum`.
3. **Firmware auf ausgewählten COM-Port flashen…** verwenden. Die neue Anwendung enthält genau die drei aktuellen Firmwaredateisätze dieses Arbeitsstands. Eine ältere Anwendung verwendet weiterhin ihre eigenen früheren Dateien.
4. Nach dem normalen Neustart **Verbinden / Lesen** wählen und die Rolle sowie `version=0.11.10` prüfen. WLAN- und Verbundeinstellungen bleiben beim normalen Update gespeichert.
5. Für den Quellstart gilt standardmäßig `output/software_v11_10_callfix/firmware`. Ein abweichendes Build-Ausgabeverzeichnis lässt sich über `ELENA_FIRMWARE_OUT` festlegen. Diese Variable bezeichnet den Ordner oberhalb von `firmware`.

Das Korrekturpaket enthält unter `output/software_v11_10_callfix/firmware` je drei Dateien für Zentrale, Fahrkorb und Maschinenraum. Alle drei Varianten tragen V0.11.10. Für die zuverlässige Wiederanmeldung auch die Sprechstellen aktualisieren. Das vorhandene USB-Konfigurationstool bleibt kompatibel. Ein älteres Konfigurationstool enthält weiterhin seine damaligen Firmwaredateien; dessen Flash-Schaltfläche verwendet nicht automatisch diesen neuen Ordner.

Beim Update nur `bootloader.bin` an `0x0`, `partitions.bin` an `0x8000` und `firmware.bin` an `0x10000` schreiben. Keine vollständige Flash-Löschung und kein Factory-Image verwenden. WLAN-Zugang, Verbundschlüssel, Gerätezugang, RTC und Telemetriepuffer bleiben erhalten. Die Prüfsummen stehen in `Firmware_SHA256.json`.

## Funktionstest

1. Zentrale und Fahrkorb gleichzeitig versorgen. WLAN-Verbindung, `voice.ready=true` und `fahrkorb.online=true` abwarten.
2. Notruftaster am Fahrkorb wie gewohnt halten. Die Zentrale muss den Simulator mit seinem aktuellen Zustand anhalten.
3. Im Diagnoseprotokoll muss nach `p100_begin` und `p100_rx;D` die Bestätigung `p100_rx;A` und danach `p100_ack_voice` erscheinen. USB meldet `p100_state=VOICE`.
4. Im ELENA-Portal muss der identifizierte Notruf erscheinen. Die Annahme eines Gesprächs benötigt einen angemeldeten und erreichbaren Bedienplatz.
5. Gespräch annehmen, beide Sprachrichtungen akustisch prüfen und anschließend beenden. Nach dem Notruf bleibt die Simulation bis zum bewussten Fortsetzen angehalten.

Technische Prüfergebnisse des angeschlossenen Aufbaus werden unter `output/software_v11_10_callfix/Pruefungen` dokumentiert. Ein erfolgreicher P100-Rufaufbau ersetzt keine akustische Abnahme von Mikrofon, Lautsprecher und Echoverhalten. Die noch ausstehende optische Abnahme der vorausgehenden Displayänderung bleibt separat.

## Geräteprüfung am 16.12.2026

Zentrale und Fahrkorb wurden mit V0.11.10 aktualisiert; je drei geschriebene Flashbereiche wurden bytegleich zurückgelesen und die öffentliche Konfiguration verglichen. Zwei aufeinanderfolgende Fahrkorbrufe erreichten `VOICE` und die Vollduplex-Medienfreigabe ohne AEC-Fehler. Bei einer Testansage schaltete `central_speaking` auf beiden angeschlossenen Geräten ein und danach wieder aus. Der Anwender bestätigte beim längeren Wiederholungstest die hörbare Ansage und das sichtbare Fahrkorb-Piktogramm.

Die Zentrale erzeugte im ersten abschließenden Sprachtest rund 49,99 Audioframes pro Sekunde, ohne RTP-Pufferüberlauf. Es blieben gezählte RTP-Unterläufe, verspätete Pakete und Neusynchronisierungen; daraus wird keine vollständige akustische oder Netzwerkqualifikation abgeleitet. Nach einem gezielten Zentralen-Neustart meldete sich der weiter versorgte Fahrkorb wieder an; seine Laufzeit und Anforderungsnummer blieben erhalten, und der abgeschlossene Ruf wurde nicht erneut ausgelöst.

Die Maschinenraum-Hardware war nicht verfügbar. Deren Firmware und acht gemeinsame UI-Testansichten wurden gebaut bzw. aus dem tatsächlichen Zeichencode gerendert. Ein durchgängiges Gespräch mit angemeldetem menschlichem Bedienplatz und ein Standort-Langzeittest bleiben außerhalb dieser Geräteprüfung.
