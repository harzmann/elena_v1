# Headless 1.5.2: Übertragungsverzögerungen und Liveanimation

Stand: 16. Dezember 2026. Copyright © 2026 Jörg Harzmann.

## Befund am Raspberry Pi 1 B

Die bisherige Version 1.4.0 hatte ein physisches SQLite-WAL von 3.355.080.832 Bytes
bei einer Hauptdatenbank von 85.618.688 Bytes. Die logischen Nutzdaten waren dabei
begrenzt; das zusätzliche Schreibjournal wurde unter kontinuierlichen Schreibern
und Lesern nicht zuverlässig zur Wiederverwendung freigegeben. Die vorhandene
Einstellung `journal_size_limit` begrenzt ein aktives WAL allein nicht.

Der Checkpoint lief bisher alle fünf Sekunden mit `PASSIVE`, ohne die eigenen
Schreiber und Leser kurz zu koordinieren. Unter Dauerlast konnte das Journal
weiter wachsen. Die Gerätemessung zeigte auf SD-I/O wartende Schreiber- und
Checkpoint-Threads. Weder Unterspannung noch thermische Drosselung wurden gemeldet;
es waren rund 100 MiB RAM verfügbar. Eine parallele zweiminütige Servermessung
zeigte keine vergleichbaren langen Sperrwartezeiten (maximal rund 96 ms beobachtete
Abfragedauer). Ein zentraler Serverumbau war für diese Korrektur nicht erforderlich.

Nach einer kurzzeitigen Systemaufrufverfolgung folgte eine weitere Messung ohne
Tracing über 149 Sekunden. Der bereits vorhandene Rückstau stieg von rund 227 auf
376 Sekunden; es wurden nur 3,44 Meldungen/s lokal quittiert. Der zuletzt gemessene
lokale Schreibvorgang erreichte 22,3 Sekunden. Diese Phase begann mit bestehendem
Rückstau und ist kein neutraler Vergleich zweier leer gestarteter Warteschlangen.
Sie zeigt, dass sich das Problem im Dauerlauf über die zuvor beobachteten 44 Sekunden
hinaus verstärken konnte. Die Tracing-Messung wird wegen ihres Zusatzaufwands nicht
als normale Betriebsleistung gewertet.

## Änderung

- Ab 4 MiB WAL prüft der Hintergrunddienst ungefähr alle zwei Sekunden, ob ein
  koordinierter `TRUNCATE`-Checkpoint möglich ist. Eigene Schreibtransaktionen und
  kurze Lese-Snapshots werden dafür kurz angehalten. Ein fremder Leser oder ein
  laufender CSV-Export darf den Checkpoint aufschieben; es wird nichts erzwungen.
- Neue Nutzdaten werden verlustfrei mit zlib gespeichert. Bestehende JSON-TEXT-
  Datensätze bleiben lesbar. Vor Übertragung und CSV-Export entsteht wieder der
  vollständige ursprüngliche UTF-8-JSON-Inhalt. IDs, Reihenfolge und logische
  Speichergrenzen ändern sich dadurch nicht.
- WAL und `synchronous=FULL` bleiben erhalten. Lokale Löschbestätigungen werden
  weiterhin erst nach dem dauerhaften Commit freigegeben. Es gibt keine zeitliche
  Ausdünnung oder Zusammenfassung wichtiger Zustandsmeldungen.
- Neue Ereignisse und Quittierungen werden bis zu 200 ms gesammelt, maximal
  64 neue lokale Ereignisse pro Commit. Eine Vergleichsvariante mit 500 ms brachte
  keinen nachgewiesenen Latenzvorteil und wird deshalb nicht beibehalten.
- `/api/transport` zeigt zusätzlich WAL-Größe, Checkpointdauer und Blockierung.

## Liveanimation

Die bisherige Schachtansicht erhielt während gleichbleibender Fahrzustände teils
nur alle fünf Sekunden eine neue Position. Die allgemeine Statusabfrage im Browser
lief einmal pro Sekunde; die kurze CSS-Animation konnte diese Lücke nicht schließen.

`/api/live?lift=N` liest jetzt nur den ausgewählten simulierten Aufzug direkt aus
dem aktuellen Modell. Der Browser fragt ohne überlappende Anfragen ungefähr alle
200 ms nach und interpoliert Kabinenposition und Türöffnung über 240 ms. Die
Kabine verwendet eine CSS-Transformation. Es gibt keine vorausberechnete Fahrt.
Pause und Modellzustände bleiben maßgeblich; ohne Antworten bleibt der letzte
Stand mit einem Hinweis sichtbar. Ausgeblendete Browserfenster reduzieren die
Abfragen, die Browseroption für reduzierte Bewegung wird berücksichtigt.
Die Liveabfrage erzeugt keine zusätzlichen SD- oder Telemetriedatensätze. Reale
Quellen erhalten auf diesem Weg keine simulierten Ersatzwerte.

## Prüfung vor Installation

37 Headless-/Protokolltests bestanden, darunter bytegleicher UTF-8-Replay,
gemischte alte/neue Speicherung, Rückstellung und erneute Übertragung,
Neustartfestigkeit, ein zunächst blockierter und später erfolgreicher Checkpoint,
unveränderte Telemetriezähler bei Liveabfragen, Pause, Authentifizierung und
Ausschluss realer Quellen. Vier zusätzliche Prüfungen am fertigen ZIP bestanden:
Programmeinstieg mit 16 Aufzügen und abruptem Neustart, Installerprüfung sowie
Manipulationsschutz für Webdateien und native Bibliothek sowie vollständige PNG-
Signatur und CRCs aller Bildblöcke. Der Paketbau normalisiert ausschließlich
Textdateien; die mitgelieferte Logo-Quelldatei bleibt bytegleich erhalten.

Die Paket-, Herkunfts- und Artefaktprüfungen erfolgen vor Auslieferung. Die native
Bibliothek wird auf ARMv6 gebaut und vor dem Umschalten separat gegen den
Quellstand und ihre Prüfsumme geprüft. Private Belege und Zugänge bleiben außerhalb
des Installationspakets. Das Update erhält Konfiguration und persistente Logs;
die Simulationsmodelle beginnen nach dem Dienstneustart einen neuen Lauf.

Vor dem Umschalten wurden zusätzlich 6.932 Ereigniskennungen aus dem lokalen
Zustandsarchiv unabhängig mit der Datenbank der ELENA-Webzentrale verglichen:
alle 6.932 vorhanden, keine fehlend. Der alte Ausfallpuffer war vor dem Update
vollständig übertragen. Diese Prüfung umfasst genau diesen gesicherten Ausschnitt.

## Messung nach Installation

Alle Vergleichsläufe verwendeten 16 aktive Aufzüge, fünf Sekunden periodisches
Sendeintervall und die unveränderten Geräte-, Profil- und Protokolleinstellungen.
Die Weboberfläche mit Liveanimation war geöffnet. Nach dem Wiederanlauf gab es
jeweils 45 Sekunden Einlauf und anschließend ungefähr fünf Minuten Messung.
Die Serverzeiten beziehen sich auf `received_at - effective_at` der dauerhaft
vorhandenen Telemetriezeilen. Dieser serverseitige Empfangszeitstempel und das
lokale Löschen einer bestätigten Meldung beschreiben unterschiedliche Schritte.

| Variante | Serverempfang Median | Serverempfang 95. Perzentil | Serverempfang Maximum | Meldungen |
|---|---:|---:|---:|---:|
| 1.5.0: 1 MiB, 200 ms Bündelung | 5,19 s | 12,38 s | 19,54 s | 2.976 |
| 1.5.1: 1 MiB, 500 ms Bündelung | 6,04 s | 13,69 s | 21,04 s | 2.982 |
| **1.5.2: 4 MiB, 200 ms Bündelung** | **1,82 s** | **8,85 s** | **14,64 s** | **2.930** |

Alle 2.930 Ereigniskennungen des finalen Messfensters wurden zusätzlich aus dem
lokalen Zustandsarchiv gelesen und unabhängig in ELENA nachgewiesen: 2.930 vorhanden,
keine fehlend. Alle 16 Geräte und alle vier Erfassungswege sind in jedem Lauf vertreten.
In den beobachteten Sequenzbereichen gab es keine Lücken. Die längere
Schreibbündelung brachte keinen belegten Latenzvorteil. Deshalb bleibt es in der
finalen Version bei 200 ms. Der erste Lauf hatte 31 beobachtete Checkpoints in
fünf Minuten mit insgesamt rund 109 Sekunden gemeldeter Checkpointdauer. Die
höhere WAL-Schwelle reduziert diese häufigen SD-Synchronisationen.

Finaler Lauf 1.5.2: 299,93 Sekunden, 128 Statusstichproben, keine fehlgeschlagene
Abfrage und durchgängig 16 aktive Aufzüge. Das angezeigte Alter der ältesten noch
nicht lokal quittierten Meldung lag im Median bei **2,46 Sekunden**, im
95. Perzentil bei **10,00 Sekunden**, maximal bei **14,46 Sekunden**. Die vormals
beobachteten 44 Sekunden traten in diesem Prüffenster nicht auf.

Die lokale Warteschlange hatte im Median 15,5, maximal 95 Meldungen. Im Mittel
wurden 9,69 Meldungen/s lokal quittiert. Die Verlust- und Rückstellungszähler
blieben bei null. Der Median der in den Statusstichproben zuletzt gemeldeten Schreibdauer sank
von 353 ms im 1-MiB-Lauf auf 102 ms. Es wurden neun Checkpointzyklen beobachtet. Das WAL erreichte
in den Stichproben höchstens **4.470.232 Bytes**. Die Schwelle ist ein Auslöser;
laufende Transaktionen und Leser können ihre Freigabe verzögern.

Die native ARM-Bibliothek, alle installierten Paketquellen und die drei tatsächlich
ausgelieferten Webdateien wurden gegen das finale Paket geprüft. Die ursprüngliche
Konfiguration ist identisch, fünf Sekunden Sendeintervall und alle 16 Aufzüge sind
wieder aktiv. Ein CSV-Export komprimierter Bestandsdaten wurde am Gerät geprüft.
Die neue Weboberfläche wurde neu geladen: 1.5.2, Liveanimation und ELENA-Logo
sichtbar, keine Browserfehler in der Abschlussprüfung. Zwischenpositionen der
Kabine und interpolierte Türbreiten wurden zuvor an der laufenden Oberfläche
beobachtet; eine Bildratenmessung mit 60 fps wurde nicht vorgenommen.

Ein begrenzter Prüflauf ersetzt keinen mehrtägigen Dauerlauf und keine harte
Latenzgarantie. Langsame SD-Synchronisationen verursachen weiterhin einzelne
Spitzen, während die Journaldatei nun regelmäßig zur Wiederverwendung frei wird.

Installationspaket: `output/Aufzugssimulator_RPi1_Headless_16_V1_5_2.zip`.
Bedienung: [Benutzerhandbuch](../simulator_headless/BENUTZERHANDBUCH.md).
