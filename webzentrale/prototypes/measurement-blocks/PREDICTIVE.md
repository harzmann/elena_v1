# Verlustfreie Pi-Kodierung V2

Copyright (c) 2026 Jörg Harzmann.

## Weiterentwicklung V3 und neue Erfassung

Der aktuelle Prototypschreiber verwendet standardmäßig `ELENAMB3` mit einem
Alters-Prädiktor aus begrenzten Messpunktgruppen und einer gemeinsamen
Millisekunden-Zeitbasis. Jede tatsächliche Abweichung wird vollständig gespeichert.
Der Leser akzeptiert V1, V2 und V3. `encode(..., version=2)` bleibt für einen
ausdrücklichen Vergleich mit der bisherigen V2-Darstellung verfügbar. Kleine oder
schlecht komprimierbare Blöcke können weiterhin auf V1 zurückfallen. Ein alter
V2-Leser darf V3 nicht als V2 behandeln; das neue Magic-/Versionspaar wird geprüft.

Die Pi-Software 1.6.4 erfasst für neue Daten stabile Software-Empfangszeitpunkte
je Antwort/Telegramm sowie direkte Modell-Snapshots. Zwischengespeicherte Werte
werden nicht beim Serialisieren neu datiert. Unterschiedliche Antworten bleiben
unterschiedlich datiert; Alter werden aus der monotonen Uhr bestimmt. Die API
0.22.4 erfasst einen gemeinsamen ASGI-Eingangszeitpunkt je HTTP-Batch, bevor der
Inhalt validiert oder verarbeitet wird. Wiederholungen behalten die erste bereits
gespeicherte Empfangszeit. Historische Daten und ausstehende Nachrichten werden
nicht verändert.

Diese Erfassungsänderung ist keine Umkodierung historischer Zeitstempel. Sie
ändert ausschließlich neu erzeugte beziehungsweise neu empfangene Datensätze.
Der komprimierte Archivpfad bleibt ein gesonderter Prototyp; die Bereitstellung
der neuen Erfassung aktiviert keine produktive Rohdatenmigration oder längere
produktive Aufbewahrung.

Messungen, Quellbelege und die erneute Zielbewertung liegen im
[V3-/Erfassungsbericht](../../reports/pi-acquisition-v3-20261217/ERGEBNIS.md).
Die folgenden Abschnitte dokumentieren den vorherigen V2-Versuch und dessen
erhaltene Belegstände.

Die [abgeschlossene Messung und frische Rücksicherung](../../reports/pi-block-optimization-20261217/ERGEBNIS.md) belegen unveränderte Originaldaten. V2 reduziert die getesteten Pi-Profile auf ungefähr 50,7 beziehungsweise 77,4 GB für 100 Geräte und 365 Tage einschließlich Indizes und Reserve. Die 20-GB-Grenze bleibt verfehlt.

Der zusätzliche interne Blocktyp `ELENAMB2` optimiert die bereits gespeicherten Pi-Laborwerte. Der neue Leser unterstützt weiterhin `ELENAMB1`. Der Schreiber vergleicht die tatsächliche Dateigröße beider Darstellungen und behält für jeden Block die kleinere. Der produktive Telemetriepfad, Firmware, Erfassung, Zeitauflösung und Aufbewahrung wurden nicht verändert.

## Exakte Transformationen

- Ganzzahlen erhalten wahlweise Differenz-, doppelte Differenz- oder Byte-Ebenen-Darstellung. Die Wahl erfolgt anhand gemessener komprimierter Größe einschließlich Beschreibungsaufwand. Werte außerhalb des Int64-Bereichs bleiben beliebig genaue Python-Ganzzahlen mit reversibler Varint-Darstellung.
- Bei der Byte-Ebenen-Darstellung werden Differenzen und Summen innerhalb von 64 Bit reversibel modulo 2^64 gebildet. Daraus entsteht keine Begrenzung oder Rundung der ursprünglichen Werte; Tests prüfen ausdrücklich auch Wechsel zwischen kleinstem und größtem Int64.
- Zeitstempel werden weiterhin exakt als Mikrosekunden und ursprüngliche Formatbeschreibung behandelt. Bei Messpunkten mit ganzzahligem `age_ms` dient `Zeitpunkt + age_ms * 1000` als reversible Hilfsgröße. Alter und Zeitpunkt bleiben unabhängig rekonstruierbar erhalten.
- Für jede Zeitspalte werden absolute Darstellung, Paketbezugszeit sowie vorheriger beziehungsweise erster gültiger Messpunkt verglichen. Es wird keine Kausalität oder Gleichheit behauptet; jede tatsächliche Abweichung wird vollständig gespeichert.
- Messpunktalter und passende Roh-/Nutzwertspalten können ebenfalls exakt gegeneinander vorhergesagt werden. Fehlende Werte und explizites Null bleiben über die unveränderten Präsenz-/Nullzustände getrennt.
- Zstandard und begrenztes LZMA2 werden als alternative verlustfreie Entropiekodierungen verglichen. LZMA2 verwendet ein festes Dictionary von 1 MiB. Der Decoder begrenzt die Ausgabelänge und prüft Ende und angehängte Bytes. [Python: LZMA und Filterketten](https://docs.python.org/3/library/lzma.html#specifying-custom-filter-chains)

Der Decoder stellt zunächst die vollständige V1-Spaltendarstellung wieder her. Deren bestehender Leser prüft danach sämtliche rekonstruierten Werte und den Originaldatensatz-Hash. Dadurch bleiben auch Uhrzeitformate, Offset, Nachkommastellen, simulierte/ungültige/unbekannte Werte, Arrays, leere Container und ursprüngliche Datentypen erhalten. Ein defekter Prädiktor, beschädigte Daten oder widersprüchliche Längen führen zum Abbruch, nicht zu Ersatzwerten.

Ältere Software, die ausschließlich V1 kennt, kann neue V2-Blöcke nicht lesen. Eine spätere Aktivierung benötigt deshalb einen getesteten Leser für beide Formate. Im Versuch bleiben die alten Originalarchive erhalten; die neuen Blöcke werden in einer getrennten Datenbank abgelegt. Das Testimage ist kein Auslieferungsbuild.

Archivabfragen, historische Dublettenprüfungen und Ablaufprüfungen verwenden echte PostgreSQL-Server-Cursor. Dadurch lädt der Datenbanktreiber einen langen Zeitraum nicht vorab vollständig in den Client. Die allgemeine historische Konfliktprüfung bleibt hinsichtlich Laufzeit linear und ist weiterhin kein freigegebener Dauer-Aufnahmepfad für einen vollständigen Jahresbestand.

## Reproduzierbarer Versuch

```powershell
python tools/run_pi_block_optimization.py
```

Der Einstieg führt vor Seiteneffekten den Herkunftsguard aus, baut ein lokales Testimage und prüft dessen tatsächlich verwendete Prototypdateien. Er verwendet ausschließlich das interne Compose-Testnetz und ausdrücklich erlaubte Testdatenbanken. Eine bereits gefüllte neue Datenbank wird vom Snapshotimport nicht überschrieben; ein vorhandenes Rücksicherungsziel wird bewahrt und abgewiesen. Produktionsdienste und vorhandene Belegstände werden nicht ersetzt.

Nach einem abgebrochenen Größenversuch kann `--resume` die bereits vollständig gespeicherte Originalkopie verwenden. Vor der Weiterverwendung werden Bestand und sämtliche enthaltenen Originalfelder erneut gegen die unveränderte Eingabedatei geprüft. Die Indexprobe verwendet 64-Bit-Zwischenrechnungen auch für ihre synthetischen Zeitbereiche.

Die Eingabe ist derselbe private, unveränderte Export wie im ersten Prototypversuch. Beide vollständigen Pi-Archive werden mit sämtlichen Zusatzfeldern verglichen und im neuen Format gespeichert. Für den direkten 20-GB-Vergleich wird exakt die bisherige Variante verwendet, die nur `id`, `event_id` und `digest` aus der Größenprobe auslässt. Auch dort bleiben **alle Messwerte, alle Zeitangaben einschließlich Empfangszeiten und alle Qualitätsinformationen** erhalten. Die real gespeicherte Originalkopie und ihre Rücksicherung behalten sämtliche Felder.

V1 und V2 werden aus identischen Eingabestapeln physisch in PostgreSQL kalibriert. Die Hochrechnung umfasst 100 Geräte, 365 Tage und einen zusätzlichen Kalendertag Puffer, ein vollständig aufgebautes Jahresverzeichnis, zehn Prozent zusätzliche Blockfragmentierung, 4 GB weitere ELENA-Daten-/Betriebsbudgets und 4 GB freie Reserve. Die Verzeichnisgröße berücksichtigt die tatsächlich beobachteten Stapelgrenzen, nicht allein die maximale Datensatzanzahl.

Rohdaten, Datenbank-Dumps und Buildkontexte bleiben außerhalb des Repositorys. Ergebnisse und Prüfsummen liegen unter `webzentrale/reports/pi-block-optimization-20261217/`. Es werden keine zukünftigen Messwerte erzeugt, keine vorhandenen Werte neu simuliert und keine Zeitpunkte der Vorlage geändert. Eine Hochrechnung aus einem Tagesfenster ist keine Materialisierung des vollständigen Jahresbestands.
