# 24-Stunden-Auswertung: Raspberry Pi 1 B mit 16 Aufzügen

Stand: 17. Dezember 2026. Copyright © 2026 Jörg Harzmann.

## Ergebnis

**Ein unveränderter, kontinuierlicher und verlustfreier 24-Stunden-Lauf von
Headless 1.5.2 ist nicht nachgewiesen.** Im Messfenster gab es einen Pi-Neustart,
mehrere Simulator-Neustarts, weitere virtuelle Laufwechsel und Firmwareänderungen.
Außerdem sind **3.711 verworfene Meldungen** belegt. Die Untersuchung selbst hat
keinen Dienst neu gestartet, keine Simulation angehalten und keine Konfiguration
verändert; der Pi läuft weiter.

Der Transport war über lange Strecken schnell. Zwei längere Übertragungsstörungen
bestimmen jedoch die hohen Verzögerungen. Die Aussage „ohne Zustandsänderungen zu
verlieren“ ist für diesen Lauf nicht erfüllt. Welche einzelnen Zustandswechsel in
den verworfenen Meldungen standen, lässt sich mit den erhaltenen Daten nicht
vollständig rekonstruieren.

![Stundenverlauf von Latenz, Leistung und Messabdeckung](assets/Headless_24h_Dauerlauf_2026-12-17.png)

## Zeitraum und Belegumfang

- Exaktes Fenster: **16.12.2026, 20:03:58,162 bis 17.12.2026, 20:03:58,162 Uhr CET**
  (19:03:58,162 UTC bis zum gleichen Zeitpunkt am Folgetag; genau 86.400 Sekunden).
- Der Beobachter beendete seine Erfassung nach dem vorgesehenen zehnminütigen
  Nachlauf am 17.12. um 20:13:58 Uhr. „complete“ bezeichnet das Erreichen dieses
  Endes, nicht die Fehlerfreiheit des Simulatorbetriebs.
- Beide Messdateien wurden unverändert vom Pi in das private Belegverzeichnis
  übertragen und gegen die auf dem Pi berechneten SHA-256-Prüfsummen geprüft.
- PC-Anfang und Pi-Daten wurden chronologisch zusammengeführt. An der Übergabe
  wird eine mögliche Überlappung zugunsten der Pi-Daten aufgelöst; Zähler werden
  nicht doppelt summiert.
- Innerhalb des Fensters: **1.431 Minutenstichproben**, davon **1.039 mit gültigem
  HTTP-Status** und **1.430 mit Linux-Leistungsdaten**. Die Dateilesung fand eine
  unvollständige JSON-Zeile; sie wurde erhalten und nicht als gültige Messung gezählt.
- Die größte Messlücke betrug **454,55 Sekunden**, zwischen 09:38:21 und 09:45:55 Uhr
  am Morgen des Pi-Neustarts. Kurze Ereignisse zwischen Stichproben sind nicht
  vollständig beobachtbar.
- Die Serverauswertung verwendet die tatsächlichen PostgreSQL-Telemetriezeilen
  dieser 16 Geräte. Die Rohdaten, Gerätekennungen und Zugangsdaten bleiben privat.

## Empfang durch ELENA

**890.042 Meldungen** aller 16 Geräte liegen für das Fenster in ELENA vor.
**889.960** davon besitzen einen Messzeitpunkt und werden für die folgende
Ende-zu-Ende-Auswertung verwendet. Bei 82 Meldungen fehlt der Messzeitpunkt;
deren ersatzweise gesetzte Empfangszeit wäre keine belastbare Laufzeitmessung.
Es wurden keine `time_skew`-Kennzeichnungen gefunden.

| Kennzahl | Messzeitpunkt bis serverseitiger Empfang |
|---|---:|
| Median | 1,98 s |
| 95. Perzentil | 12,48 s |
| 99. Perzentil | 1.206,84 s = 20 min 6,84 s |
| Maximum | 2.221,59 s = 37 min 1,59 s |
| Mittelwert | 36,84 s |

Der serverseitige Zeitstempel `received_at` und die anschließende lokale Löschung
einer quittierten Meldung sind unterschiedliche Schritte. Die Tabelle beschreibt
`received_at - effective_at` bei vorhandenem Messzeitpunkt; sie ist keine reine
Netzwerk-Roundtripmessung. Der Durchschnitt von rund 10,30 empfangenen Meldungen/s
über das Fenster verdeckt längere Phasen ohne Empfang und späteres Nachsenden.

Für die untersuchten Geräte gab es zwei besonders große Empfangslücken:

| Letzte Ankunft → nächste Ankunft, jeweils CET | Zeit ohne neue Ankunft |
|---|---:|
| 17.12., 09:13:47,863 → 09:33:49,053 | 20 min 1,19 s |
| 17.12., 14:02:59,917 → 14:49:45,529 | 46 min 45,61 s |

Die zweite Empfangslücke ist länger als die maximale Laufzeit noch zugestellter
Meldungen: Überlaufverluste entfernen ältere Einträge aus der später messbaren
Empfangsverteilung. Aus dem maximalen Alter zugestellter Daten darf deshalb keine
Obergrenze der Ausfalldauer abgeleitet werden.

In der ersten Störung zeigten die lokalen Messungen zwischen etwa 09:14 und
09:38 Uhr `Verbindung/TLS fehlgeschlagen`. Zwei weitere Stichproben um 12:32 und
13:10 Uhr enthielten `ELENA HTTP 502`. Diese Informationen unterscheiden einen
TLS-/Netzfehler nicht abschließend von einem Problem im HTTPS-Backend. Für die
Nachmittagsstörung fehlen gültige lokale Transportdiagnosen. Eine genaue Zuordnung
zu WLAN, Router, DNS, Zertifikaten oder Serverbetrieb ist damit nicht belegt.

## Vollständigkeit und Datenverluste

Die auf dem Pi dauerhaft gespeicherten Zähler zeigen **3.711 Überlaufverwerfungen**.
Dieselbe Summe ist bereits über die je Gerät zuletzt übertragenen `log_dropped`-
Werte innerhalb des Messfensters belegt. Alle 16 Geräte sind betroffen. Die
1.5.2- und 1.6.2-Laufbereiche weisen dabei noch Verlustzähler null aus; die
Verwerfungen sind im Bereich mit **1.6.3** nachgewiesen.

Unabhängig davon fehlen **3.676 innere Sequenznummern** in 16 Sequenzlücken.
Die Prüfung wurde auf den gesamten noch aufbewahrten Datenbestand innerhalb der
jeweiligen Geräte-/Lauf-Sequenzbereiche erweitert. Die Lücken entstehen also nicht
allein durch den Zeitfilter des 24-Stunden-Fensters. Sie betreffen die Zeit zwischen
ungefähr **14:02:55 und 14:13:54 Uhr CET**. Die verbleibende Differenz von 35 zu den
3.711 Verwerfungen ist mit den erhaltenen Sequenzbereichen allein nicht aufklärbar;
an Laufgrenzen ist die letzte erzeugte, aber nicht empfangene Sequenz nicht bekannt.

Es wurden keine doppelten gespeicherten Ereignisse in den untersuchten Bereichen
gefunden. Die Datenbank erzwingt eindeutige Geräte-/Ereignis- sowie
Geräte-/Lauf-/Sequenz-Kombinationen. Wie viele HTTP-Wiederholungen serverseitig
bereits dedupliziert wurden, ist mit diesen Tabellen nicht quantifizierbar.

Die verfügbaren Stichproben und der aktuelle persistente Stand zeigen keine
RAM-Überlaufzähler und keine zurückgestellten Meldungen. Das schließt den Verlust
noch nicht festgeschriebener RAM-Inhalte bei einem Neustart nicht aus. Die Zahl
3.711 ist daher ein nachgewiesener Verlustumfang, keine garantierte Obergrenze
aller möglicherweise nie persistierten Zustandsmeldungen.

## Unterbrechungen und wechselnder Prüfstand

Die Linux-Daten enthalten zwei Systemstartkennungen und sechs verschiedene
Simulator-Prozesslaufbereiche innerhalb des Fensters. In den empfangenen Daten
finden sich insgesamt 128 Geräte-/Lauf-Kombinationen. Einige virtuelle Läufe
wechselten zusätzlich ohne Wechsel der Linux-Prozesskennung.

| Firmware im Messfenster | Empfangene Meldungen |
|---|---:|
| Headless 1.5.2 | 569.288 |
| Headless 1.6.2 | 64.561 |
| Headless 1.6.3 | 251.889 |
| Headless 1.6.4 | 4.304 |

Wesentliche beobachtete Übergänge, jeweils CET:

- gegen **09:43 Uhr** Pi-Neustart; neue Prozessdaten ab 09:45 Uhr;
- gegen **11:43 Uhr** Wechsel auf 1.6.2, weiterer Neustart gegen 11:50 Uhr;
- gegen **13:35 Uhr** Wechsel auf 1.6.3;
- zusätzliche virtuelle Laufwechsel unter anderem gegen **15:12 und 15:15 Uhr**;
- gegen **19:57 Uhr** Wechsel auf 1.6.4;
- beim Abholen bereits **1.6.5**, gestartet gegen 20:10 Uhr, außerhalb des Fensters.

In allen gültigen Statusstichproben waren 16 Aufzüge aktiv und keine Pause sichtbar.
Das ist wegen der Messlücken kein Nachweis, dass zwischen den Stichproben nie
angehalten wurde. Die verfügbaren gültigen Konfigurationsprüfsummen waren identisch.
Der spätere Konfigurationsvergleich sowie eine noch vor Fensterende angelegte
Sicherung zeigen jedoch einen Wechsel aller Aufzüge von Dauerbetrieb auf
Tagesverlauf. Der genaue Änderungszeitpunkt ist in der Statuslücke nicht festgehalten.
Das Sendeintervall blieb bei den nachweisbaren Konfigurationen fünf Sekunden.

Die erhaltenen Dienstprotokolle zeigen für die letzten Updates geordnete
Stop-/Start-Vorgänge. Ältere Journalteile und ein vollständiges vorheriges
Systemstartprotokoll waren nicht mehr vorhanden. Die Ursache des morgendlichen
Pi-Neustarts ist damit nicht abschließend belegbar.

## Messlücke durch die Beobachter-Anmeldung

Ab etwa **13:35 Uhr CET** fehlen gültige Status-/Transportwerte. Insgesamt liegen
309 Timeout-, 81 RuntimeError-, eine ConnectionRefusedError- und eine
FileNotFoundError-Stichprobe im Fenster vor. Die älteren Beobachterdateien speichern
hier nur die Fehlerklasse, nicht den HTTP-Statuscode.

Der aktuelle Hashvergleich bestätigt: Die gespeicherte Beobachter-Anmeldung passt
nicht mehr zum Webpasswort. Die inzwischen aktualisierte PC-Anmeldung funktioniert.
Das Dienstjournal enthält wiederholte lokale **HTTP-401-Antworten** und
`BrokenPipeError` nach abgebrochenen Abfragen. Dies belegt die Authentifizierungs-
problematik; eine Rekonstruktion jeder einzelnen Timeout-Ursache ist nicht möglich.
Die Linux-Leistungswerte wurden unabhängig von der HTTP-Anmeldung weiter gelesen.

Die zusätzliche CPU-Arbeit wiederholter abgewiesener Anmeldungen ist ein möglicher
Beitrag zur später höheren Last. Zusammen mit Firmware- und Verkehrsänderungen
lässt sie sich aus diesen Daten nicht isoliert beziffern. Für den nächsten Lauf
muss die Beobachter-Anmeldung bei einem Passwortwechsel mitgeführt oder von der
Bediener-Anmeldung getrennt werden; HTTP-401 und wiederholte Fehler benötigen eine
explizite Erfassung und Rücknahme der Abfragerate.

## Puffer und lokaler Speicher

Für die **1.039 gültigen Statusstichproben** gilt:

| Kennzahl | Median | 95. Perzentil | Maximum |
|---|---:|---:|---:|
| Offene Meldungen | 15 | 70,2 | 8.767 |
| Alter ältester noch nicht lokal quittierter Meldung | 2,46 s | 10,30 s | 1.237,40 s |
| RAM-Schreibwarteschlange | 0 | 50 | 144 |
| Zuletzt gemeldete Schreibdauer | 119,7 ms | 1.689,2 ms | 7.228,0 ms |
| Zuletzt gemeldete Checkpointdauer | 3.141,9 ms | 5.562,0 ms | 13.622,1 ms |

Schreib- und Checkpointwerte sind Stichproben des jeweils zuletzt gemeldeten
Vorgangs; sie bilden keine vollständige Verteilung aller Operationen ab. Die
Nachmittags-Pufferspitze fehlt in diesen Statuswerten. Ihr Überlauf ist durch
Verlustzähler und Serverdaten unabhängig belegt.

Das WAL erreichte in den gültigen Stichproben **4.461.992 Bytes** (rund 4,26 MiB).
Ein erneutes unbegrenztes WAL-Wachstum ist im beobachtbaren Teil nicht sichtbar.
Die Hauptdatenbank hatte beim späteren Lesen weiterhin 85.618.688 Bytes; das
aktuelle WAL war klein. Wegen der Statuslücke wird daraus keine absolute
24-Stunden-Obergrenze abgeleitet.

Der Ausfallpuffer war auf **32 MiB beziehungsweise maximal 65.536 Datensätze**
begrenzt. Bei etwa 10,3 Meldungen/s und aktuell rund 2,34 kB logischem Inhalt je
Meldung entsprechen 32 MiB größenordnungsmäßig **23 Minuten**. Das ist keine
Garantie für andere Lastprofile. Eine Empfangslücke von fast 47 Minuten übersteigt
diese Auslegung deutlich. Die Komprimierung senkt die physischen Schreibmengen;
die konfigurierte Puffergrenze zählt weiterhin unkomprimierte Nutzbytes.

Beim Lesen gegen 20:39 Uhr liefen alle 16 Aufzüge mit 1.6.5. Der Puffer enthielt
53 Meldungen, älteste rund 13,65 Sekunden, keine Rückstellungen und keine aktuelle
Speicherfehlermeldung. Der historische Verlustzähler blieb bei 3.711. Der große
Rückstau ist damit abgebaut; verlorene Einträge sind dadurch nicht wiederhergestellt.

## Leistung des Pi 1 B

Die folgenden Angaben stammen aus den verfügbaren Linux-Daten über alle
Firmwareabschnitte. Intervalle über Neustarts und negative Zählersprünge wurden
nicht zu CPU-/I/O-Differenzen verrechnet.

| Kennzahl | Ergebnis |
|---|---:|
| Simulator-CPU, zeitgewichtetes Mittel | 73,65 % eines Kerns |
| CPU gesamt beschäftigt, ohne I/O-Warten | 79,85 % im zeitgewichteten Mittel |
| I/O-Warten | 7,63 % im zeitgewichteten Mittel |
| Simulator-CPU, 95. Perzentil der Intervalle | 84,20 % |
| Simulator-RSS, Median / Maximum | 32,05 / 38,24 MiB |
| Höchster gemeldeter Prozess-Speicherstand VmHWM | 38,25 MiB |
| Simulator-Swap, beobachtetes Maximum | 12,25 MiB |
| Verfügbarer Systemspeicher, Minimum | 62,35 MiB |
| Temperatur, Median / Maximum | 46,54 / 49,77 °C |
| Blockgerät-SD-Schreibmenge | mindestens 18,13 GB (16,89 GiB) |
| Blockgerät-SD-Lesemenge | mindestens 0,84 GB |

Die Schreibmenge umfasst das gesamte SD-Blockgerät einschließlich Betriebssystem,
Swap, Protokollen und Updates. Sie kann nicht vollständig dem Simulator zugeordnet
werden. Über Neustarts oder Messlücken nicht auswertbare Intervalle sind darin
nicht enthalten. Beobachtet wurden weiterhin SD-Checkpointspitzen im Sekundenbereich.

Der Pi besitzt damit begrenzte CPU-Reserve. Ein unbegrenztes Prozessspeicherwachstum
ist in den Stichproben nicht sichtbar; mehrere Prozess- und Versionswechsel
verhindern aber einen einheitlichen 24-Stunden-Speicherlecknachweis.
Der aktuelle Drosselungsstatus war `0x0`; die beobachteten Temperaturen liefern
keinen Hinweis auf ein thermisches Problem. Frühere Spannungs-/Kernelereignisse
vor dem Neustart sind mangels erhaltenem Journal nicht ausschließbar.

Die größte in gültigen Statusstichproben bekannte Simulationsverspätung lag bei
4,70 Sekunden. Dieser Zähler beschreibt den jeweiligen Prozesslauf und ist keine
lückenlose Messung sämtlicher 20-ms-Schritte. Aus den Messdaten folgt keine harte
Echtzeitgarantie.

## Vergleich mit der vorherigen Optimierung

Der kurze Test am 16.12. hatte Median 1,82 s, P95 8,85 s und Maximum 14,64 s.
Die **ersten 13 Stunden** dieses Fensters mit 478.833 empfangenen Meldungen hatten
Median **1,56 s**, P95 **7,21 s**, P99 **9,79 s**, Maximum **28,50 s**. Damit ist über
einen längeren anfänglichen Abschnitt ein guter Normalbetrieb belegt.

Der Gesamtzeitraum enthält dagegen Ausfälle, Überläufe, Neustarts und wechselnde
Firmware/Verkehrseinstellungen. Seine schlechten Randwerte dürfen nicht als reine
Dauerlaufmessung einer unveränderten 1.5.2 interpretiert werden. Ebenso dürfen die
guten Medianwerte den nachgewiesenen Datenverlust nicht verdecken.

## Nächste Schritte

1. Die Übertragungsunterbrechungen zeitlich mit Netzwerk-, TLS- und Serverprotokollen
   korrelieren. Für den nächsten Test sind dauerhaft begrenzte Diagnoseprotokolle
   und unterscheidbare Fehlerarten statt nur „Verbindung/TLS fehlgeschlagen“ nötig.
2. Den Ausfallpuffer auf eine festgelegte Ausfalldauer auslegen. Für eine Stunde bei
   der hier beobachteten Größenordnung sind etwa 87 MB logische Nutzdaten nötig;
   beispielsweise 128 MiB plus passende Datensatzgrenze und Lastreserve prüfen.
   Priorität hat der Erhalt der Zustandsmeldungen. Diese Auswertung ändert keine Grenze.
3. Die Beobachter-Anmeldung korrigieren und Fehler/Timeouts mit Statuscode sowie
   Backoff erfassen. Der Minutenmesslauf braucht eine sichtbare Gesundheitsanzeige.
4. Einen neuen 24-Stunden-Lauf mit festgehaltener Firmware und Konfiguration starten;
   Änderungen währenddessen separat terminieren. Erst ein solcher Lauf kann als
   kontinuierlicher, unveränderter und verlustfreier Nachweis bewertet werden.

## Stundenwerte

Die Zeiträume beginnen jeweils zur Minute 03:58 des Messbeginns, nicht zur vollen
Kalenderstunde. Empfangszahlen enthalten alle Meldungen; die Stundenperzentile
verwenden `effective_at` einschließlich der insgesamt 82 Meldungen ohne eigenen
Messzeitpunkt. Die Hauptkennzahlen oben schließen diese 82 Meldungen aus.

| Beginn CET | Empfangene Meldungen | Median | P95 | P99 | Maximum | gültiger Status / Stichproben |
|---|---:|---:|---:|---:|---:|---:|
| 16.12. 20:03 | 36.277 | 1,62 s | 7,61 s | 10,03 s | 15,33 s | 61 / 61 |
| 16.12. 21:03 | 36.246 | 1,85 s | 7,98 s | 10,75 s | 15,71 s | 59 / 59 |
| 16.12. 22:03 | 37.144 | 1,90 s | 8,20 s | 10,76 s | 15,66 s | 60 / 60 |
| 16.12. 23:03 | 36.837 | 1,52 s | 7,24 s | 9,85 s | 15,53 s | 60 / 60 |
| 17.12. 00:03 | 36.658 | 1,69 s | 7,52 s | 10,09 s | 13,91 s | 60 / 60 |
| 17.12. 01:03 | 37.179 | 1,57 s | 7,27 s | 9,82 s | 18,60 s | 60 / 60 |
| 17.12. 02:03 | 36.286 | 1,38 s | 6,86 s | 9,32 s | 15,50 s | 60 / 60 |
| 17.12. 03:03 | 36.623 | 1,38 s | 6,67 s | 9,03 s | 13,83 s | 60 / 60 |
| 17.12. 04:03 | 37.351 | 1,45 s | 6,93 s | 9,39 s | 14,04 s | 60 / 60 |
| 17.12. 05:03 | 37.081 | 1,49 s | 6,42 s | 8,62 s | 12,23 s | 60 / 60 |
| 17.12. 06:03 | 37.585 | 1,46 s | 6,52 s | 8,72 s | 14,09 s | 59 / 59 |
| 17.12. 07:03 | 36.868 | 1,44 s | 6,55 s | 8,70 s | 18,42 s | 60 / 60 |
| 17.12. 08:03 | 36.698 | 1,62 s | 7,61 s | 11,32 s | 28,50 s | 60 / 60 |
| 17.12. 09:03 | 31.131 | 7,01 s | 1.027,25 s | 1.168,08 s | 1.240,62 s | 53 / 54 |
| 17.12. 10:03 | 36.621 | 1,49 s | 7,04 s | 9,68 s | 14,28 s | 59 / 59 |
| 17.12. 11:03 | 33.480 | 1,72 s | 8,57 s | 16,59 s | 90,93 s | 57 / 60 |
| 17.12. 12:03 | 36.554 | 1,69 s | 7,48 s | 10,20 s | 31,37 s | 60 / 60 |
| 17.12. 13:03 | 32.685 | 2,11 s | 8,99 s | 19,73 s | 73,00 s | 31 / 60 |
| 17.12. 14:03 | 23.014 | 914,26 s | 2.044,30 s | 2.153,90 s | 2.221,59 s | 0 / 60 |
| 17.12. 15:03 | 34.853 | 2,35 s | 9,62 s | 36,71 s | 108,98 s | 0 / 60 |
| 17.12. 16:03 | 45.291 | 3,11 s | 10,80 s | 13,97 s | 18,86 s | 0 / 59 |
| 17.12. 17:03 | 46.720 | 3,10 s | 10,55 s | 13,34 s | 18,15 s | 0 / 60 |
| 17.12. 18:03 | 46.480 | 2,93 s | 10,55 s | 13,30 s | 19,81 s | 0 / 60 |
| 17.12. 19:03 | 44.380 | 3,11 s | 11,78 s | 26,96 s | 110,14 s | 0 / 60 |

## Verlustvergleich je Aufzug

„Innere Sequenzlücke“ zählt ausschließlich fehlende Nummern zwischen vorhandenen
Nachbarn derselben Geräte-/Laufkennung. Der Verwerfungszähler erfasst zusätzlich
nicht auf diese Weise lokalisierbare Verluste.

| Aufzug | Empfangene Meldungen | Verwerfungszähler im Fenster | innere Sequenzlücken |
|---|---:|---:|---:|
| 01 | 58.541 | 237 | 237 |
| 02 | 35.533 | 200 | 200 |
| 03 | 47.537 | 246 | 234 |
| 04 | 46.508 | 243 | 243 |
| 05 | 59.020 | 291 | 287 |
| 06 | 57.210 | 200 | 200 |
| 07 | 58.358 | 209 | 209 |
| 08 | 58.673 | 257 | 253 |
| 09 | 58.581 | 252 | 237 |
| 10 | 58.133 | 276 | 276 |
| 11 | 59.683 | 213 | 213 |
| 12 | 58.460 | 249 | 249 |
| 13 | 58.939 | 186 | 186 |
| 14 | 58.081 | 201 | 201 |
| 15 | 58.186 | 180 | 180 |
| 16 | 58.599 | 271 | 271 |

Vergleich: [Durchsatz-/Latenzoptimierung vom 16.12.](Headless_Latenz_2026-12-16.md).
Erfassung: [Beobachter auf dem Pi](Headless_24h_Messwerterfassung.md).
Die einmalige geplante Auswertung endet mit diesem Bericht. Private Rohdaten und
Prüfbelege sind nicht Bestandteil des Berichts oder eines Installationspakets.
