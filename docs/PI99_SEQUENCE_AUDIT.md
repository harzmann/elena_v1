# Pi99: Pi97-Wiederholung mit Typzuordnung

Copyright (c) 2026 Joerg Harzmann.

Abgeschlossen: 7200 s reale Referenzsprache in 24 × 300-s-Gesprächsfenstern, 540-s-Einzelruf, tatsächliche Software-Neustarts von Pi und Fahrkorb sowie 300-s-Nachtest. Kein einzelnes ununterbrochenes Zweistundengespräch. Ohne Headset keine akustische Qualitäts- oder Gesamtlatenzfreigabe.

| Merkmal | Pi97 | Wiederholung Pi99 |
|---|---:|---:|
| RTP für Wiedergabe vermisst | 0 | 0 |
| RTP verspätet verworfen | 0 | 0 |
| Pi-Mikrofonpuffer leer | 0 | 3 |
| Pi-Mikrofonpuffer übergelaufen | 0 | 0 |
| Fahrkorb-Wiedergabepuffer leer | 0 | 0 |
| Lokale Audio-Übergabe endgültig abgewiesen | 0 | 0 |
| Audio am Pi während des Messfensters abgewiesen | 0 | 0 |
| Lokale Treiber-Sendeversuche fehlgeschlagen | 0 | 0 |
| Lokale Datagramme nach Frist verworfen | 0 | 0 |
| Vom Pi gemeldete lokale Sequenzsprünge | 7 | 11 |
| In Referenzfenstern fehlend, auch im vollständigen Mitschnitt | 7 | 11 |
| Davon Audio | unbekannt | 11 |
| Davon Heartbeat | unbekannt | 0 |
| Davon anderer bekannter Typ | unbekannt | 0 |
| Typ weiterhin unbekannt | 7 | 0 |

Die Quelle sendete je Gespräch 300 s Referenzsignal. Wie bei Pi97 schließen die Status-/Zählerfenster einen etwa fünfsekündigen Nachlauf ein; hier liegen sie zwischen 305.19 und 305.26 s. Die Tabelle verwendet diese gleichen Zählerfenster. Zusätzlich außerhalb liegende Ereignisse werden separat ausgewiesen.

Lokaler Weg: Fahrkorb über Büro-WLAN zum per LAN angebundenen Pi; Pi über LAN zur Hetzner-Pilotzentrale. Pi-WLAN und Service-AP aus, Web-Oberfläche über LAN verfügbar. Lokal PCM16k/16bit/mono mit 256 kbit/s je Richtung, extern PCMA64k. Vollduplex und Reserven 21/17/22 unverändert. Büro-Fremdverkehr war nicht kontrolliert.

## Was die neue Erfassung beweist

Der Fahrkorb protokolliert in einem begrenzten PSRAM-Ring Sequenz, Pakettyp, Boot-/Sitzungskontext, lokale Sendeversuche und deren endgültiges Ergebnis. Der Pi-Mitschnitt wird mit diesen Senderdaten abgeglichen. Die Aufzeichnung enthält keine Audioinhalte, Schlüssel oder Authentifizierungs-Tags. Puffer, Protokoll und Authentifizierung wurden dafür nicht geändert. Die Pi-Relay-Klasse ist im AST mit dem Pi97-Stand identisch.

Die zugeordneten Kandidaten wurden lokal jeweils im ersten Versuch angenommen. Erzeugung bis zur abgeschlossenen SDK-Übergabe: 0.862 bis 2.220 ms. Dies misst die API-Übergabe und bestätigt noch keine Funkzustellung.

Aus den Referenzfenstern fehlen auch im vollständigen Mitschnitt 11 Datagramme: {'AUDIO': 11}. Zuordnung des Fehlerabschnitts: {'SDK_to_Pi_kernel_delivery': 11}. Eine erfolgreiche SDK-Übergabe beweist keine Funkzustellung. Fehlt das Paket schon am Pi-Netzeingang, liegt diese Lücke vor dessen Socket-/Sprachverarbeitung; die genaue Trennung zwischen Sendetreiber, Funk, AP und Weiterleitung braucht weitere Messpunkte.

Ein lokales Audio-Datagramm enthält 20 ms Mikrofonsignal. Ein fehlendes Frame kann bestehen, obwohl ein vorgefüllter Puffer nie leer wird. Deshalb bedeutet Unterlaufzähler null keine verlustfreie Ende-zu-Ende-Sprache. Ebenso können vom Pi oder Asterisk neu erzeugte fortlaufende RTP-Sequenzen lokale Auslassungen verdecken. Eine tatsächlich hörbare Dauer wurde nicht gemessen.

Außerhalb aller gemessenen Sprachfenster wurden zusätzlich folgende auditierte fehlende Nummern erfasst: {'AUDIO': 2}. Sie gehören nicht zur Referenztabelle.

Ein beobachteter Mikrofon-Unterlauf folgt einer 460.5-ms-Ankunftspause der Fahrkorbpakete. Gleichzeitig kamen 23 Hetzner-TLS-Datenpakete mit höchstens 24.6 ms Abstand an; der Pi gab 23 lokale Audioframes mit höchstens 21.0 ms Abstand aus. Das spricht gegen einen allgemeinen Stillstand der Pi-Empfangsverarbeitung. Nach der lokalen Pause wurden 27 Audioframes in 100 ms nachgeliefert. Die genaue Trennung innerhalb des lokalen Treiber-/Funk-/AP-/Weiterleitungswegs bleibt eine zusätzliche Diagnoseaufgabe.

In den Fahrkorb-Statusstichproben: mindestens 91116 Byte freies internes SRAM, kleinster beobachteter größter freier Block 42996 Byte, Energiesparmodi [0], Funkdiagnose aktiv: False, zusätzliche WLAN-Trennungen: 0. Dies sind Statusstichproben, keine kontinuierliche Speicherbelegung.

Der unabhängige RTP-Mitschnitt am Server vor Asterisk zeigt im Referenzlauf 0 Sequenzlücken vom Pi zum Server und 0 in Gegenrichtung. Fortlaufende, vom Pi neu erzeugte RTP-Nummern ersetzen fehlende lokale Mikrofonsamples nicht.

Die sieben historischen Pi97-Nummern fehlen auch außerhalb der Gesprächsfenster im gesamten alten Mitschnitt. Ihre Typen lassen sich daraus nachträglich nicht bestimmen. Sie bleiben ausdrücklich unbekannt.

## Nachtests und Verzögerung

540-s-Test: RTP vermisst/zu spät 0/0, Pi-Mikrofon leer 0, Fahrkorb-Wiedergabe leer 0, lokale Sequenzsprünge 0.

300-s-Nachtest nach den Neustarts im Leerlauf: RTP vermisst/zu spät 0/0, Pi-Mikrofon leer 0, Fahrkorb-Wiedergabe leer 0, lokale Sequenzsprünge 1.

Die nominelle Startreserve bleibt 720 ms abwärts und 420 ms aufwärts. Die Messinstrumentierung ergänzt keine weitere Audio-Pufferreserve. Tatsächlich gemessene Pufferverweildauern stehen in den Phasenbelegen; Netzwerk-, Codec- und Akustiklatenz sind zusätzlich zu betrachten.

Gemessene mittlere Pufferverweildauer im Referenzlauf: RTP-Puffer im Pi 407.7 ms, Wiedergabepuffer im Fahrkorb 330.0 ms. Dies sind getrennte Komponentenmessungen, keine akustische Ende-zu-Ende-Latenz.

## Belege und Grenzen

[Vergleich](../tmp/service_web23/pi99/comparison.json), [Dauerlauf](../tmp/service_web23/pi99-full/summary.json), [jede einzelne Lücke](../tmp/service_web23/pi99/sequence-classification.json), [Neustarts](../tmp/service_web23/pi99/restart-checks.json), [Abschlusszustand](../tmp/service_web23/pi99/final-state.json).

Fertige Firmware vollständig zurückgelesen; installierte Pi-Dateien erneut gegen den Auslieferungsbeleg geprüft. Normale Rufrichtlinie 180 s wiederhergestellt. Eine getrennte AP-Untersuchung ist gesondert zu bewerten und gehört nicht zur Referenztabelle. Keine Serien-, Akustik-, SPE- oder 4G-Freigabe aus diesen Versuchen.

Die Anmeldung am tatsächlichen FRITZ!Repeater 3000 gelang. Begrenzte Leerlauf-Kalibrierungen wurden regulär beendet; die unterstützte Browser-Downloadfunktion lieferte jedoch keine auswertbare Datei. Der Zugriff auf die interne Downloadverwaltung wurde von der Browser-Sicherheitsprüfung wegen des gesperrten Browserprotokolls abgewiesen. Deshalb wurde kein weiterer Sprachlauf als AP-Messung ausgegeben. Kein WMM-, Kanal-, Funk-, Sicherheits- oder Beschleunigungsparameter wurde geändert. Die genaue Trennung zwischen Fahrkorb-Treiber/Funk und AP-interner Weiterleitung bleibt offen.
