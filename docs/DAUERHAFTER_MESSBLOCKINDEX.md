# Dauerhafter Messblock- und Identitätsindex

Stand: 17.12.2026, Backend 0.24.1. Copyright (c) 2026 Jörg Harzmann.

## Freigabestand

Die dauerhafte Übernahme ist implementiert. Für den ausdrücklich neu angeforderten Simulationslauf werden Identitätsprüfung und Nachlieferungsfenster auf **72 Stunden** umgestellt. Die frühere 30-Tage-Variante bleibt in historischen Testberichten dokumentiert.

**Die bisherige pauschale Abnahmesperre wird auf ausdrücklichen Benutzerwunsch aufgehoben.** Die Konfiguration muss gemeinsam `raw_days=3`, `identity_days=3`, `ingest_max_age_days<=3` und `archive_72h_enabled=true` setzen. Ein einzelner alter Schalter oder eine versehentlich reduzierte Frist reichen nicht. Einen HTTP-Endpunkt zur Freigabe gibt es nicht.

Die automatische Löschung prüft jeden betroffenen Block: vollständiges Rohdaten-/Identitätspaar, verifizierte Stunden einschließlich Eingabe-Prüfsummen, keine offenen Berechnungsaufträge und abgeschlossene Vorgangsnachweise. Rohmessblock, zugehörige SQL-Kopien und abgelaufener Identitätsblock werden gemeinsam entfernt. Ein einzelner geprüfter Grenzwert je Gerät bleibt als Vorgänger der ersten noch vorhandenen Stunde erhalten. Damit bleiben Zählerdifferenzen über die Aufbewahrungsgrenze korrekt.

Dokumentierte Datenlücken sind zulässig. Ein leeres Vorgangsfenster muss dafür mit Zeitbereich, leerem Inhaltshash und passendem, geprüftem Journaleintrag nachweisbar sein. Ein fehlgeschlagener oder ausstehender Verarbeitungsschritt ist dagegen kein Nachweis und hält die betroffenen Daten zurück. Die Prüfung wartet nicht auf nachzuliefernde Messwerte.

Die Rohdatenfrist zählt ab Empfang, das Nachlieferungsfenster ab Messzeitpunkt. Vollständige Blöcke und abgeschlossene Stunden werden als Einheit geprüft; der tatsächliche Löschzeitpunkt kann deshalb etwas nach der 72-Stunden-Grenze liegen. Der Worker bearbeitet begrenzte Gruppen einmal pro Minute und pausiert bei Sprachverbindungen. Fehler oder größere Rückstände können die Aufbewahrung verlängern und sind im Status `last_expiry_check` sichtbar.

`measurement_hot_compaction_enabled` steuert ausschließlich die Entfernung einer redundanten SQL-Kopie **nach** vollständiger, geprüfter Übernahme in einen weiterhin vorhandenen Rohmessblock. Dies ist keine altersabhängige Rohdatenlöschung. Der Schalter ist standardmäßig aus; für den neuen Pilotlauf wird er nach erfolgreicher Prüfung der verlustfreien Übernahme aktiviert. Damit sammeln sich nicht zusätzlich zu den Messblöcken drei Tage umfangreiche SQL-Kopien an.

## Datenweg und dauerhafte Strukturen

1. Die Annahmetransaktion speichert die Originalmeldung, ihre Geräte-/Bootidentität und einen Übergabeauftrag gemeinsam. Eine positive Empfangsbestätigung erfolgt erst nach Commit.
2. Der Hintergrundprozess sammelt bis zu 512 Meldungen desselben Geräts und Boots. Kompression läuft außerhalb der Gerätetransaktion. Vor Veröffentlichung wird die unveränderte Quelle erneut geprüft.
3. Ein vollständiger Rohmessblock und ein unabhängiger Identitätsblock werden gemeinsam geschrieben und unmittelbar zurückgelesen. Fehler lassen die ursprünglichen Daten und den Übergabeauftrag bestehen.
4. Auswertungen und Fehlerfenster lesen SQL-Daten und Messblöcke gemeinsam. Identische ursprüngliche Datensätze werden einmal gelesen; abweichende Kopien verursachen einen Fehler.

Die Alembic-Migration `0ce10d240012` ergänzt fünf Tabellen:

| Tabelle | Zweck |
|---|---|
| `measurement_blocks` | Verlustfreie Originalmeldungen mit Geräte-, Anlagen- und Kundenzuordnung sowie Zeitbereich und vollständigen Prüfsummen |
| `measurement_receipts` | Unabhängige, blockweise Identitätsnachweise mit Ereignis-UUID, Sequenz, vollständigem SHA-256, Empfangs-/Auswertungszeit und Qualität |
| `measurement_boots` | Exakte angenommene Sequenzbereiche einschließlich Lücken und geprüfter Vorgängermeldung |
| `measurement_queue` | Kurzlebige, atomare Übergabe aus der bisherigen SQL-Speicherung |
| `measurement_state` | Wiederaufsetzbarer Altbestandsscan und Fehlerzustand |

Die Empfangsnachweise besitzen keinen Löschverbund zum Rohmessblock. Beide Fristen werden ausdrücklich geprüft. Ein Bloom-Filter beschleunigt ausschließlich die Kandidatensuche. Eine Bestätigung beruht immer auf einem exakten Schlüsselvergleich und vollständiger Prüfsumme. Beschädigte Filter dürfen keine Wiederholung verbergen. Ein bloßer höchster Sequenzstand beweist keine identische Meldung; nicht belegbare Wiederholungen innerhalb des Nachlieferungsfensters führen zu einem wiederholbaren Fehler und keiner positiven Bestätigung. Meldungen außerhalb des Fensters werden abschließend abgewiesen.

Alle ursprünglichen Messfelder, Quellkennungen, Boot-/Ereigniskennungen, Sequenzen, Mess-/Empfangs-/Auswertungszeitpunkte, Punktzeitpunkte, Alterswerte und Qualitätsangaben bleiben im Rohblock erhalten. Unterschiedliche Schreibweisen eines exportierten SQL-Zeitstempels werden auf denselben exakten UTC-Zeitpunkt mit Mikrosekunden geprüft; es wird nicht gerundet. Ursprüngliche Exportdateien und ihre Prüfsummen bleiben unverändert.

## Schutz des laufenden Piloten

Die Blockbildung pausiert bei laufenden Sprachverbindungen und bei Unterschreiten der Speicherreserve zuzüglich 1 GiB. Ein exklusiver, nicht blockierender PostgreSQL-Advisory-Lock verhindert mehrere gleichzeitige Übergabeprozesse. Altbestandsscan und einzelne Kompressionsschritte sind begrenzt; neue Empfangsbestätigungen warten nicht auf die Kompression. Aktuelle Stunden werden im Worker höchstens einmal pro Minute neu aufgebaut; Änderungen bleiben bis dahin in der Bearbeitungswarteschlange.

Die Weboberfläche bleibt bei Version 0.23.0, da ihre Quellen unverändert sind. Der Backendstand 0.24.1 wird samt Migration und übertragenen Dateien geprüft. Vor dem Deploy wird ein nativer Datenbankdump erstellt. Der Reset verwendet diese geprüfte Sicherung erneut, sofern sie höchstens 15 Minuten alt ist; andernfalls erstellt er eine neue Sicherung.

Eine Rückkehr zu einer älteren Anwendung ist nur unmittelbar möglich, solange die SQL-Kopien erhalten sind. Nach Aktivierung der verlustfreien SQL-Übernahme erfordert ein älterer Stand die Wiederherstellung dieser Kopien aus den Blöcken oder die passende Datenbanksicherung. Ein bloßer Imagewechsel reicht dann nicht.

## Vollständigkeits- und Wiederherstellungsprüfung

`measurement_audit.audit()` verwendet einen konsistenten PostgreSQL-Snapshot. Ein temporäres Eindeutigkeitsverzeichnis prüft Datensatz-, Geräte-/Boot-/Sequenz- und Ereignisidentitäten über sämtliche Blöcke. Es wird nicht dauerhaft pro Messung gespeichert. Kontrolliert werden:

- Rohblock- und Identitätsprüfsummen, Zähler, Zeitbereiche und Zuordnungen;
- sämtliche noch vorhandenen Originalfelder gegen ihre Blockkopien;
- abgeschlossene Stunden gegen die vollständigen Eingabe-Prüfsummen;
- Vorgangsjournale und gespeicherte Fehler-/Vorgangsfenster;
- fehlende und noch nicht vollständig bearbeitete Nachweise.

Die Prüfung ändert keine Quelle und erteilt selbst keine Löschfreigabe. Ein erfolgreicher isolierter Test ersetzt weder einen Dauerlasttest noch die externe Wiederherstellung. Die Konfigurationsfreigabe für automatische 72-Stunden-Aufbewahrung erfolgt unabhängig davon auf ausdrücklichen Benutzerwunsch; die Prüfungen pro Block bleiben bestehen.

Reproduzierbare lokale Prüfwege:

```text
python tools/run_durable_index_check.py new
python tools/run_durable_index_check.py old
python tools/restore_durable_index_check.py new
python tools/restore_durable_index_check.py old
python tools/summarize_durable_capacity.py
python tools/check_durable_runtime.py --name runtime-check
```

Die Testwerkzeuge sind auf eindeutig benannte isolierte Datenbanken beschränkt. Originalmessungen und native Dumps liegen außerhalb des Repositorys; die Berichte enthalten Zähler, Größen und Prüfsummen. `resume_durable_fixture.py` dient ausschließlich der dokumentierten Fortsetzung eines isolierten Altbestandstests.

## Kapazitätsprüfung

Die Berichte unter `webzentrale/reports/durable-measurement-index-20261217/` enthalten tatsächliche PostgreSQL-Tabellen-, TOAST- und Indexgrößen. Für 100 Geräte werden die vollständigen Verzeichnisse aufgebaut; die komprimierten Nutzdaten stammen aus echten Pi-Meldungen. Die Referenzrate beträgt rund 52.588 Meldungen je Gerät und Tag. Eine höhere dauerhafte Rate erhöht den Bedarf entsprechend.

Die historische Rechnung umfasst 72 Stunden vollständige Rohblöcke, 30 Tage exakte Identität, die langfristigen Stunden-/Aggregatdaten und Bootverzeichnisse; zusätzlich ist eine Variante mit 72 Stunden Identität ausgewiesen. Hinzu kommen gemessene Indexkosten, Verzeichnisaufschläge und folgende explizite Budgets: 0,5 GB Übergabe, 4 GB Fehlerfenster, 2 GB Vorgänge, 1 GB Dokumente/Stammdaten, 1 GB WAL sowie 4 GB freie Reserve. Diese Budgets sind Annahmen und müssen unter realem Störungs- und Dokumentenaufkommen überwacht werden; sie sind keine unbegrenzte Archivgarantie.

Die aktuelle Einstellung hält Stundenauswertungen 24 Monate, damit auch Vergleiche zum Vorjahr möglich bleiben. Zusätzlich wird eine Variante mit ausschließlich 365 Tagen Auswertungsdaten ausgewiesen. Diese zweite Variante ist eine Hochrechnung aus den gemessenen Strukturen und ändert die Einstellung nicht.

Beim vor dem kontrollierten Neustart untersuchten Pi-Bestand ergaben sich mit 30 Tagen Identität **38,93–40,28 GB** mit 24 Monaten Auswertung beziehungsweise **31,90–32,88 GB** mit nur 365 Tagen. Mit 72 Stunden Identität wären es **29,21–30,54 GB** beziehungsweise **22,18–23,15 GB**. Diese Werte gelten für die damalige Referenzrate, nicht als neue Vorhersage des Tagesprofillaufs.

**Das 20-GB-Ziel ist nicht abgenommen.** Dafür wird nach dem bewussten Neustart ein vollständiges Tagesprofil neu gemessen; Wochenend-/Wochentagsunterschiede erfordern einen längeren Lauf. Weitere Ansatzpunkte sind die doppelte Ablage ähnlicher Stundeninformationen in `long_term_hours` und `aggregates`, kompakte typisierte Stundenfakten sowie die Kosten zufälliger Ereignis-UUIDs und vollständiger Inhaltsprüfsummen. Die Aufbewahrung ist aktiviert, die Kapazitätszusage ist damit nicht erteilt.

## Kontrollierter Neustart der Simulation

`tools/start_fresh_simulation.py --apply` ist eine einmalige Wartungsaktion für den ausdrücklich angeforderten vollständigen Bewegungsdatenreset. Sie prüft Quell-/Artefaktbelege, laufende Gespräche und eine native Sicherung. Anschließend werden Rohmeldungen, Mess-/Identitätsblöcke, Übergabewarteschlangen und bisherige Stunden-/Aggregatauswertungen atomar zurückgesetzt. Kunden, Anlagen, Geräte, Berechtigungen, Kontrollrufüberwachung, Vorgänge und archivierte Nachweise bleiben erhalten.

Eine dauerhafte Startgrenze und die bisherigen Boot-Sequenzstände verhindern, dass alte gepufferte Meldungen erneut in den neuen Lauf eingehen. Ausgeschlossene Altmeldungen werden eindeutig quittiert, damit sie den Geräteausgangspuffer nicht blockieren. Batch-Antworten weisen ihre Anzahl als `excluded_previous_run` aus. Die Zählerstände der Simulatoren werden nicht verändert; die neue Auswertung beginnt mit den beobachteten Differenzen des neuen Laufs.

`python tools/check_durable_runtime.py --scope simulation --name runtime-check` prüft den neuen Startzeitpunkt, verbliebene Meldungen vor dem Reset, frischen Empfang, Blockpaare und die tatsächlich wirksame Aufbewahrung. Die Datei `webzentrale/reports/simulation-run-20261217/reset.json` enthält die ausgeführte Aktion. Der erneute Aufruf des Resetwerkzeugs wird nach erfolgreicher Anwendung abgewiesen.
