# Halb-/Vollduplex-Vergleich: bereinigte Hardwaremessung

18.12.2026. Copyright (c) 2026 Joerg Harzmann.

Halbduplex zeigte in dieser Messung keinen belastbaren Vorteil fuer die
Sprachqualitaet. Es halbierte die Audioabgaben der Zentrale an den Fahrkorb
ueber den Richtungswechselzyklus, beseitigte aber weder Ankunftsschwankungen
noch Wiedergabeluecken. Beim Umschalten kommt eine zusaetzliche Sprachsperre
hinzu. Aus dieser begrenzten Reihe wird keine allgemeine Sprachfreigabe abgeleitet.

## Aufbau

Unveraenderte Firmware: Zentrale 0.11.27, Fahrkorb 0.11.16. Lokale PC-
SIP/RTP-Gegenstelle ueber Ethernet, ESP32 im Betriebs-WLAN; Service-AP,
Anzeige und Simulator unveraendert. Begrenzte Webstatus-Abfrage alle zehn
Sekunden. Reihenfolge full-half-half-full, je sechs 30-Sekunden-Bloecke,
insgesamt rund zwoelf Minuten plus Auf-/Abbau. Beide Geraete wurden vor
jedem Fenster warm gestartet. Die PC-Sprechtaste wechselte alle 30 Sekunden.
Alle vier P100-Verbindungsaufbauten benoetigten einen Senderversuch; keine
externen Anrufe, keine Soundkartenwiedergabe und keine akustischen Aufnahmen.

Die ersten zwei Sekunden jedes Blocks wurden als Umschaltphase getrennt
erfasst. Die stabilen Messzeiten betrugen 337.40 s full und
336.98 s half. 24/24 stabile Bloecke bestaetigten den
angeforderten Modus und Medienbereitschaft, ohne Epochenwechsel innerhalb
der ausgewerteten stabilen Fenster. Es gab keinen Verbindungsabbruch und
keinen automatischen Halbduplex-Rueckfall in dieser bereinigten Reihe.

## Ergebnisse der stabilen Abschnitte

| Messgroesse | Vollduplex | Halbduplex |
|---|---:|---:|
| Fehlende RTP-Sequenznummern am PC, gesamter erfasster Anruf | 0 | 0 |
| Zentrale RTP-Unterlaeufe | 1 | 0 |
| Verspaetete / bei Wiedergabe fehlende PC-Frames, jeweils | 17 | 18 |
| Leere Fahrkorb-Wiedergabeframes | 33 | 22 |
| Fahrkorb-FIFO-Verwerfungen | 31 | 12 |
| Aktivierte Fahrkorb-Wiedergabe, 20-ms-Frames | 337.42 s | 168.82 s |
| Leerframequote bei aktivierter Wiedergabe | 0.1956 % | 0.2606 % |
| Audio-SDK-Abgaben Zentrale -> Fahrkorb pro Sekunde | 50.00 | 25.05 |
| Audio-SDK-Abweisungen Zentrale -> Fahrkorb | 0 | 0 |

Die Rohzahl 22 statt 33 Leerframes bedeutet keine Verbesserung: Im Halbduplex
war die Fahrkorb-Wiedergabe nur etwa halb so lange eingeschaltet. Bezogen
auf die aktive Wiedergabe war ihre Lueckenquote hier etwas hoeher. Die
Unterschiede zwischen den einzelnen Fenstern sind groesser als dieser
mittlere Unterschied; es wird kein allgemeiner statistischer Vorteil oder
Nachteil fuer saemtliche Funkbedingungen behauptet.

| Fenster | Modus | zentrale Unterlaeufe | PC spaet | Fahrkorb leer | FIFO verworfen | Leerframequote |
|---|---|---:|---:|---:|---:|---:|
| 1 | full | 0 | 15 | 26 | 25 | 0.3083 % |
| 2 | half | 0 | 6 | 13 | 8 | 0.3081 % |
| 3 | half | 0 | 12 | 9 | 4 | 0.2132 % |
| 4 | full | 1 | 2 | 7 | 6 | 0.0830 % |

Fehlende Wiedergabeframes, verspaetete Pakete und FIFO-Verwerfungen sind
nicht als voneinander unabhaengige Verluste zu addieren. Die PC-Frames
fehlten zum Abspieltermin; die RTP-Headeraufzeichnung zeigt, dass im
gesamten jeweiligen Anruf keine Sequenznummer ausblieb. Auch im Halbduplex
traten am PC Ankunftsabstaende bis rund 168 ms auf, im Vollduplex bis rund
127 ms. Es gab keine PC-Pufferueberlaeufe in den stabilen Auswertefenstern.
Die Header enthalten keine Sprachdaten. SDK-Abgaben beweisen allein keine
Zustellung des lokalen Fahrkorb-UDP-Pakets; fuer diesen Link bleiben die
Fahrkorb-Empfangs- und Wiedergabezaehler massgeblich.

Einschliesslich Umschalt-/Anlaufphasen wurden ueber die gesamten
Sprachfenster 35 / 32
Fahrkorb-Leerframes und 33 / 12
FIFO-Verwerfungen (full / half) gezaehlt. Zentrale RTP-Unterlaeufe insgesamt:
1 / 0.

## Satzanfaenge beim Richtungswechsel

Alle zwoelf Halbduplex-Wechsel aenderten die Medienepoche. Die neue
Medienbereitschaft wurde erstmals nach 538.7
bis 569.1 ms beobachtet
(Median 555.5 ms).
Das ist eine durch USB-Abfrageintervalle begrenzte Steuerzeitmessung,
keine genaue akustische Stummdauer. Im Vollduplex aenderten die zwoelf
entsprechenden Sprechtastenwechsel keine Medienepoche und sperrten die
laufenden Sprachwege nicht.

Die Fahrkorb-Firmware leert bei Epochenwechsel die Audiowarteschlangen und
sperrt den Kontext fuer 160 ms, bevor sie bestaetigt. Der reale gemeinsame
C++-Controller und Mischer wurde zusaetzlich mit markierten Anfangsframes
und synthetischen ACK-Zeiten von 160, 200 und 300 ms geprueft: 12/12
Szenarien in beiden Richtungen bestanden. Im Halbduplex gingen die vor
Freigabe eingespeisten Anfangsframes verloren; im Vollduplex blieben die
Anfangsmarker bei denselben Sprechtastenwechseln erhalten. Dies bestaetigt
das digitale Risiko beim sofortigen Sprechen, ersetzt aber keine Aufnahme
und keinen Nachweis tatsaechlich abgeschnittener Silben.

Der akustische End-to-End-Test bleibt offen. Der Benutzer muss zuerst das
Headset-Mikrofon vor den Fahrkorb-Lautsprecher und danach den Headset-Hoerer
vor das Fahrkorb-Mikrofon legen. Wiedergabe, Aufnahme und Sequenzvergleich
koennen anschliessend automatisiert werden.

## Einfluesse der bestehenden Implementierung

Die AEC verarbeitet bei gesundem Backend auch im Halbduplex weiter. Die
Wiedergabe-Startreserve betraegt im Vollduplex vier Frames, im Halbduplex
null. Beide Modi wurden mit ihrer bestehenden Implementierung verglichen.
Der RTP-Takt zur PC-Gegenstelle bleibt in beiden Modi bei 20 ms; gesperrte
Richtungen transportieren dort Stille. Weniger Fahrkorb-UDP-Verkehr bedeutet
somit keine automatische Halbierung des RTP-/Internetverkehrs.

Das aktuelle Internet-/Standard-SIP-Profil fordert in mediaUpdate()
unabhaengig von der gespeicherten Praeferenz Vollduplex an. Ein blosses
Setzen von half waere dort kein echter Gegenversuch. Diese Ergebnisse
betreffen deshalb den lokalen WLAN-/Verarbeitungsvergleich, keinen
Halbduplex-Test ueber Hetzner. Die bestehende Firmware wurde dafuer nicht
veraendert.

## Verworfene Vorreihe und korrigierte Messaufzeichnung

Die erste strenge Vorpruefung duplex47 beobachtete einen automatischen
Verhandlungsrueckfall nach etwa 27 s. Die anschliessende umfangreichere
Reihe duplex48 wurde im letzten Full-Fenster nach einem RTP-Zeitablauf
abgebrochen. Die PC-Gegenstelle meldete dort eigene scheduler_slip-
Ereignisse nahe den umfangreichen laufenden JSON-Speicherungen. Ihr
Jitterpuffer kann nach einem Taktverlust dauerhaft aus dem Takt bleiben.

Das wurde isoliert reproduziert: 600 lueckenlos zugestellte Eingangspakete,
aber eine einmalige 400-ms-Abspielpause fuehrten zu 323 Playout-Fehlframes
und 340 Pufferabweisungen; ohne Pause waren beide Werte null. Solche
Zaehler beweisen daher keine entsprechenden Netzpaketverluste. Die
Vorreihe wird nicht als sauberer Modusvergleich ausgegeben. Ihre Daten
bleiben als Fehlernachweis erhalten; nicht jedes dort beobachtete Ereignis
ist damit abschliessend kausal zugeordnet.

Die bereinigte Reihe duplex50 schreibt grosse Messdateien ausschliesslich
bei ruhender Gegenstelle und zeichnet pro RTP-Paket nur Zeit/Sequenz/
Zeitstempel/SSRC auf. Waehrend ihrer Gespraeche gab es keine PC-Takt-
ueberschreitungen und keine dauerhafte Pufferentgleisung. Der allgemeine
Umgang des PC-Jitterpuffers mit extern verursachten langen Taktpausen wurde
hier nicht durch eine DSP-Aenderung veraendert.

## Abschlusszustand

Die komplette oeffentliche Zentralenkonfiguration wurde gegen den
Ausgangsstand verglichen und wiederhergestellt. Eine anschliessende,
unabhaengige USB-Abfrage bestaetigte Zentrale 0.11.27 und Fahrkorb 0.11.16,
Leerlauf, Cloud-Bereitschaft, Fahrkorb-/Audio-/AEC-Bereitschaft und aktiven
Service-AP. Die Puffer-Firmware 0.11.17 wurde nicht uebertragen.

Messdaten: tmp/service_web23/duplex50.json, duplex50-summary.json,
duplex50-header-summary.json, duplex50-final-status.json.
