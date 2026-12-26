# ESP32-S3: WLAN-Sprachpuffer und Wiederanlauf

Aktueller, längerer Hetzner-Vergleich vom 19.12.2026: [Büro-AP / direkter Service-AP / Service-AP aus](VOICE_WLAN_AP72.md). Die neuen Messungen zeigen weitere Fehler und zwei Gesprächsabbrüche; der folgende Bericht dokumentiert den früheren Prüfstand.

Stand: 18.12.2026, abschließende Auswertung dieser Messreihe.

**Empfang und Pufferung sind verbessert; eine vollständig lückenfreie WLAN-Sprachverbindung ist noch nicht nachgewiesen.** Die Wiederanläufe funktionieren im aktuellen Prüfaufbau. Einzelne verspätete Frames, ein interner Speicherfehler und kurze akustische Pegelabsenkungen bleiben offen. Dieser Bericht erteilt keine Freigabe für den Serienbetrieb.

## Installierter Stand

- Zentrale **0.11.32**, Fahrkorb **0.11.22**.
- Offizielle Firmware-Builds; Bootloader, Partitionstabelle und Firmware beider Geräte vollständig aus dem Flash zurückgelesen und gegen die übertragenen Dateien geprüft.
- Abschließend stimmen die 199 kanonischen Firmware-Quelldateien mit dem eingefrorenen Buildstand überein. Fertige BIN-Identitäten und sämtliche Datei-Prüfsummen wurden erneut geprüft.
- Betriebszugänge und öffentliche Gerätekonfiguration wiederhergestellt. Service-AP aktiv, Zentrale wieder mit dem tatsächlichen Hetzner-Pilot verbunden, Fahrkorb online, kein Testgespräch aktiv. Temporäre eigene Pilot-Testendpunkte entfernt; Aufnahmen und Serverbelege mit Prüfsummen gesichert.

| Gerät | Firmware-SHA256 |
|---|---|
| Zentrale | `444a7f246e49969642f9837c7678f4d11a17f895910e835fd3b7f3b57368f8e9` |
| Fahrkorb | `a047579e00ce538655a3c9164418d66adbb3038d62f6ebc8a7a2a33a0117498e` |

## Umgesetzte Korrekturen

1. RTP-Puffer von acht auf 16 Plätze vergrößert; nominelle Anfangsreserve von 80 auf 160 ms angehoben. Fahrkorb-Wiedergabe ebenfalls mit 16 Plätzen und 160 ms Reserve im Vollduplexbetrieb. Mikrofonempfang der Zentrale von fünf Plätzen ohne Anfangsreserve auf 16 Plätze mit 160 ms Reserve umgestellt. Unterläufe, Verwerfungen und Medien-Epochen werden getrennt erfasst.
2. Die kleine SDK-UDP-Empfangswarteschlange wird durch eigene, über `select` geweckte Empfangsaufgaben früh geleert. Stations- und lokaler RTP-Empfang verwenden jeweils eine begrenzte Übergabe mit 32 PSRAM-Plätzen. Pro Socket bleibt genau ein Leser. Vor Schließen und Wiederverwendung des Deskriptors wird die Übergabe der Verbindungsgeneration quittiert. HMAC-, Sitzungs- und Medienprüfung erfolgen weiterhin im bisherigen Verarbeitungspfad.
3. Im aktuellen Stand laufen diese begrenzten Empfangsaufgaben tatsächlich auf **Kern 0 mit Priorität 19**, oberhalb der SDK-TCP/IP-Aufgabe mit Priorität 18 und unterhalb der WLAN-Aufgabe mit Priorität 23. Das entlastet den Audiokern und verbessert die zeitnahe Socket-Abholung. Dieser letzte Schritt erhöht die Pufferreserve nicht erneut.
4. Mikrofon-Uplink des Fahrkorbs mit ToS 160 priorisiert; tatsächliche Socket-Einstellung wird zurückgelesen. Im vorangegangenen Vergleich 0/160/160/0 wurden sieben/null/null/drei Mikrofon-Unterläufe gezählt. Dies ist ein Hinweis auf den Nutzen der Priorisierung, keine Garantie für das WLAN oder den gesamten Internetweg.
5. Beim WLAN-Aufbau wird die stärkste Zelle der konfigurierten SSID über alle Kanäle gewählt. Kein zusätzlicher Scan während eines Gesprächs.
6. Die PC-Testgegenstelle kann nach einem längeren Stau wieder begrenzt auf frische Pakete desselben Streams synchronisieren. Alte oder fremde Pakete dürfen dies nicht auslösen. Damit wird ein zuvor möglicher dauerhafter Stillstand der Testgegenstelle vermieden.

AEC, I²S, Codec sowie die Prioritäten der Audio- und Hauptaufgaben wurden durch die letzte Empfangskorrektur nicht verändert. HMAC und Stations-Sendeformat bleiben erhalten. Die bestehende erneute Quittierung eines wiederholten gültigen P100-Telegramms bleibt aktiv. Weboberfläche und Simulator behalten ihre Zurückstellung während des Notrufs; in den geprüften Gesprächsfenstern war die Simulator-Sperre aktiv.

Die Audionutzdaten der Mikrofon-Empfangspuffer der Zentrale liegen im PSRAM; die Fahrkorb-Wiedergabe bleibt im internen Speicher. DSP-Arbeitsspeicher und RTOS-Steuerdaten bleiben intern. Die vergrößerte USB-Statusantwort der Zentrale nutzt PSRAM. Dies vermeidet unnötigen zusätzlichen Druck auf den internen WLAN-/DMA-Speicher.

## Latenz und Grenzen der Puffer

160 ms bezeichnet die nominelle Anfangsreserve einer Stufe, nicht die gesamte Sprachlaufzeit und keine garantierte Überbrückung beliebiger Verzögerungen. Gegenüber dem ursprünglichen Stand entstehen durch die zwei Empfangsstufen abwärts nominell bis zu 180 ms zusätzliche Startreserve; aufwärts kommen an der Zentrale nominell 160 ms hinzu. Die lokale PC-Testgegenstelle verwendet ebenfalls 160 statt 80 ms RTP-Reserve; sie ist vom produktiven Hetzner-Sprachserver zu unterscheiden.

Die Wiedergabepuffer bleiben auf 16 Frames begrenzt; ein Frame entspricht 20 ms. Größere Staus dürfen deshalb weiterhin hörbare Unterbrechungen und begrenzte Verwerfungen verursachen. Die Tests prüfen dann ausdrücklich die Wiederaufnahme. Die Firmware wurde nicht durch unbegrenzte Puffer oder fortlaufendes verstecktes Neuanlaufen scheinbar fehlerfrei gemacht.

## Ergebnisse mit 0.11.32 / 0.11.22

| Prüfung | Umfang | Ergebnis |
|---|---|---|
| WLAN-Vollduplex, Service-AP an | 553,32 s, Webstatus alle zehn Sekunden, Sprechrichtungswechsel | Keine gezählten RTP-Verluste an Zentrale oder PC; keine Mikrofon-/Fahrkorb-Unterläufe oder FIFO-Verwerfungen. Keine AEC-/I²S-/Speicherfehler oder unerwarteten Neustarts. |
| Fahrkorb direkt am ESP32-Service-AP | 540,83 s, externer Sprachzweig über Büro-WLAN zum PC | Mikrofon und Fahrkorb ohne Unterlauf/Verwerfung; im externen RTP-Zweig jeweils zwei verlorene Frames an Zentrale und PC. Gesamtlauf deshalb nicht verlustfrei. Ursprüngliches Fahrkorb-WLAN anschließend wiederhergestellt. |
| Kontrollierter Stationsstau | 100 und 140 ms, jeweils auf- und abwärts, authentifizierte Datagramme unverändert und in Reihenfolge weitergeleitet | Keine zusätzlichen Unterläufe oder FIFO-Verwerfungen in diesen vier Versuchen. Übergaben mit 32 Plätzen ohne Überlauf. |
| Kontrollierter Stationsstau oberhalb der Reserve | 400 ms in beiden Richtungen | Abwärts sechs Fahrkorb-Unterläufe und sechs FIFO-Verwerfungen; aufwärts elf Mikrofon-Unterläufe und acht FIFO-Verwerfungen. Gespräch blieb bestehen; die jeweiligen anschließenden zehn Sekunden waren fehlerfrei. |
| RTP-Sendepausen | 100/140/200/400/1000/8000 ms | Alle sechs anschließenden Neuaufbauten erfolgreich. Bis einschließlich einer Sekunde blieb das bestehende Gespräch bereit. Acht Sekunden wurden durch Neuaufbau bewältigt, nicht unterbrechungsfrei überbrückt. Im Nachlauf des 200-ms-Falls blieben drei Mikrofon-Unterläufe und drei verspätete/verlorene Frames an der PC-Gegenstelle als offener Befund. |
| Wiederanlauf | Sechs Neustarts, davon zwei während eigener Testgespräche; zusätzlich drei WLAN-Neuanmeldungen | Alle neun Fälle anschließend gesprächsbereit. Beobachtete Zeit vom Resetaufruf bis beide Geräte bereit waren: 9,63–26,17 s. Drei absichtlich verlorene erste Fahrkorb-P100-Quittierungen wurden durch Wiederholung erfolgreich aufgefangen. |
| Tatsächlicher Hetzner-Pilot | Drei gültige Fenster von jeweils etwa 189 s, Service-AP an/aus/an | Mikrofon- und Fahrkorbpuffer in allen drei Fenstern ohne Unterlauf/Verwerfung. Beide AP-an-Fenster ohne RTP-Fehler. Im AP-aus-Fenster drei zu spät eingetroffene Frames, als `late` und `lost` gezählt: dieselben Frames, nicht sechs Verluste. Zusätzlich eine fehlgeschlagene interne Speicheranforderung, siehe unten. |
| Automatische akustische Messung über Hetzner | Drei gleichzeitige Auf-/Abwärtsaufnahmen à 48 s, AP an/aus/an | Alle Aufnahmen auswertbar; Details im folgenden Abschnitt. Keine zeitgleichen gezählten RTP-, Mikrofon- oder Fahrkorbpufferfehler. |
| Service-AP-Funkcheck | Tatsächlicher USB-WLAN-Adapter, direkte Route zum AP, Authentifizierung und ausgelieferte Webdatei | Bestanden. Ungeschützter Zugriff abgewiesen, Konfiguration lesbar, ausgelieferte Firmware-Identität passend. Standardzugang und Gerätekonfiguration wiederhergestellt. |
| Abschließender Typ-3-Prüfruf | Tatsächlicher Hetzner-Pilot; gespeicherten Serverdatensatz geprüft | Im ersten Versuch quittiert und regulär beendet; kein Operatoralarm. |

Die beiden längeren lokalen Gesprächsfenster umfassen zusammen etwa 18,2 Minuten, die drei gültigen Pilotfenster etwa 9,5 Minuten. Hinzu kommen Fehler- und Aufnahmeversuche. Dies ist ein begrenzter Dauertest, kein mehrstündiger oder 24-Stunden-Nachweis.

Die Neustarts waren Software- und Hardware-Warmstarts über USB/Reset, keine vollständigen Stromausfälle. Ein aktiver Fern-Neustart wurde von der Firmware korrekt abgewiesen; die gezielte Störung erfolgte danach nur am eigenen lokalen Testgespräch über den Hardware-Reset. Die Schutzfunktion wurde nicht abgeschwächt. Die Messzeiten enthalten USB-Wiedererkennung und die Abfrage des Prüfprogramms.

71 gezielte Python-Prüfungen sowie portable C++-Prüfungen der tatsächlichen Pufferlogik sind bestanden, einschließlich Sequenzüberlauf, Epochenwechsel, verzögerter Paketgruppen und begrenzter Wiederaufnahme. Eine vollständige Python-Gesamtsuite wurde wegen unabhängiger fehlender Backend-Abhängigkeiten nicht als bestanden gewertet. Die aktuelle Änderung der Empfangsaufgaben wurde zusätzlich durch offizielle Builds und die Geräteversuche geprüft.

## Was noch nicht behoben ist

Im Pilotfenster mit abgeschaltetem Service-AP betrug die größte Ankunftspause **181,17 ms**. Die Serverquelle erzeugte in den beiden ersten Pilotfenstern jeweils alle 6000 vorgesehenen Frames, ohne Taktverlust; ihre größte Sendepause lag bei etwa 26–27 ms. Eine große Pause der Testquelle erklärt die Empfangslücke daher nicht. Die Anwendungsschleife lag in diesem Fenster bei maximal etwa 19 ms Cloud-Verarbeitung. Die Verzögerung liegt vor der rechtzeitigen Medienverarbeitung; die Daten reichen jedoch nicht aus, um Internetweg, WLAN-Funkstrecke und ESP32-Treiber eindeutig gegeneinander abzugrenzen.

Im selben AP-aus-Fenster wurde **eine fehlgeschlagene Speicheranforderung über 860 Byte mit internen/DMA-Eigenschaften (`caps=2060`)** registriert. Der Zähler wechselte zwischen etwa 56 und 66 Sekunden Geräte-Laufzeit auf eins; zu diesem Zeitpunkt waren noch keine RTP-Verluste gezählt. Spätere Abfragen zeigten zunächst zwei, danach drei verspätete Frames. Ein unmittelbarer ursächlicher Zusammenhang ist damit nicht bewiesen. Die vorhandene Diagnose enthält keine Aufrufstelle. Freier Gesamtspeicher in späteren Statusabfragen widerlegt eine kurze Knappheit oder Fragmentierung nicht. Im ergänzenden Pilotfenster und den drei akustischen Versuchen trat dieser Speicherfehler nicht erneut auf. Er bleibt dennoch ein offener Befund.

Die genannten Restfehler dürfen weder als vollständig behoben noch allein dem Büro-AP zugeschrieben werden. Fehler traten auch ohne Service-AP auf; im direkten ESP32-AP-Versuch blieben ebenfalls einzelne Fehler des externen RTP-Zweigs. Auch die ESP32-Empfangsverarbeitung ist damit nicht vollständig als mögliche Mitursache ausgeschlossen.

Die verbesserte Stationspufferung und Socket-Abholung haben die zuvor regelmäßig beobachteten lokalen Unterläufe in den beiden längeren aktuellen Fenstern beseitigt. Ein statistischer Nachweis für beliebig lange Laufzeiten folgt daraus nicht. Größere Reserven würden zusätzliche Sprachverzögerung verursachen und wurden nach dem aktuellen Stand nicht weiter erhöht.

## Automatisierte akustische Auswertung

Das positionierte PC-/Headset spielte und erfasste Referenzsequenzen gleichzeitig in beiden Richtungen über die Fahrkorbsprechstelle und die tatsächliche Pilot-Notrufzentrale. Auswertung im Sprachband 300–3000 Hz, je Aufnahme sechs Zeitabschnitte. Alle 18 Abschnitte jeder Richtung hatten eine verwendbare Referenzausrichtung; keine abgeschnittenen Sample-Spitzen.

| Service-AP | Abwärts: fehlende Energie, Kandidaten | Aufwärts: fehlende Energie, Kandidaten | Aufwärts: größte lokale Laufzeitschwankung |
|---|---:|---:|---:|
| an | 0 ms | 120 ms | 20 ms |
| aus | 0 ms | 60 ms | 40 ms |
| an | 0 ms | 200 ms | 40 ms |

Diese Angaben sind Summen auffälliger 20-ms-Fenster je 48-s-Aufnahme, keine belegten zusammenhängenden Ausfälle. Der Server erzeugte jeweils alle 2400 Referenzframes und meldete aufwärts keine fehlenden Sequenznummern. Zeitgleich wurden keine RTP-/Stationsübergabe-Verluste, Mikrofon-Unterläufe, Fahrkorb-Unterläufe oder FIFO-Verwerfungen gezählt. Deshalb lassen sich die aufwärts auffälligen Pegelabsenkungen nicht als nachgewiesene Netzpaketverluste erklären. AEC, akustische Kopplung, Pegelregelung und zeitliche Zuordnung sind weiter zu unterscheiden. Die meisten Auffälligkeiten lagen am Anfang; nicht alle. Abwärts wurden keine fehlenden Anfänge erkannt. Das ist kein Nachweis für natürliche Satzanfänge beim Halbduplex-Umschalten; diese aktuelle Messreihe lief im Vollduplexbetrieb.

Für die menschliche Abnahme bleiben ein Gespräch in beiden Richtungen, gleichzeitiges Sprechen, Verständlichkeit bei leiser Sprache und Hintergrundgeräusch sowie subjektives Echo und Verzögerung erforderlich. Dafür wird vor Ort weiterhin Mitwirkung benötigt. Weitere Tonsequenzen lassen sich automatisiert wiederholen; sie ersetzen diese Beurteilung nicht.

## Testgrenzen und Nachvollziehbarkeit

Alle externen Sprachversuche nutzten eigene zeitlich begrenzte Pilot-Testgegenstellen. Die Typ-3-Prüfrufe prüften den tatsächlichen Serverweg und seine Quittierung, lösten aber keinen Operator-/PSTN-Notruf aus. Lokale Fahrkorbrufe wurden über den gemeinsamen Alarmhandler per USB ausgelöst; eine physische Tastenprüfung gehört nicht zu diesem Nachweis. SPE und ein unabhängiger 4G-Zugang standen in dieser Messreihe nicht zur Verfügung.

Der dritte ursprünglich geplante Pilotdurchlauf brach vor dem gültigen Messfenster an einer kombinierten Aufnahmebedingung für Pufferstand, RSSI und freien internen Speicher ab. Der einzelne auslösende Wert wurde nicht gespeichert und ist unbekannt. Die Konfiguration wurde laut Abschlussprotokoll wiederhergestellt. Ein Fehler im Speichern des Prüfprogramms ließ die abschließenden Fehler-/Wiederherstellungsfelder im ursprünglichen JSON aus; dieses Original bleibt erhalten. Der Speicherpfad wurde im Prüfprogramm korrigiert und ausschließlich das fehlende Fenster in einer neuen Ergebnisdatei erfolgreich nachgeholt. Die ursprüngliche Reihe wird nicht nachträglich als bestanden markiert.

Frühere fehlgeschlagene Wiederanlauf-Prüfungen wurden unter anderem durch zwischengespeicherte Online-Zustände, veraltete Windows-USB-Handles und einen ungeeigneten absoluten Uptime-Vergleich verursacht. Der aktuelle Prüflauf verlangt frische Bootzustände, öffnet nach USB-Wiedererkennung nur lesende Abfragen erneut und respektiert die aktive Neustartsperre der Firmware.

Lokale Messbelege unter `tmp/service_web23/`: `rx70station.json`, `rx70-station-analysis.json`, `rx70tests.json`, `direct-ap70.json`, `recovery70.json`, `pilot-endurance-wlan70cloud.json`, `pilot-endurance-wlan71cloud.json`, `acoustic70/analysis-voiceband.json`, `wlan70ap.json`, `final-type3-check70.json`, `rx70-summary.json` und `final-evidence71.json`. Die Zusammenfassung erhält fehlgeschlagene und erfolgreiche Teilläufe getrennt. Ungefilterte Prüfaufnahmen und Gerätekonfigurationen sind keine Releasebestandteile.
