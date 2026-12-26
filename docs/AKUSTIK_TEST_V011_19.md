# Automatisierter akustischer Vergleich

Copyright © 2026 Jörg Harzmann.

`tools/acoustic_bench26.py` stellt eine isolierte lokale SIP-Gegenstelle bereit,
konfiguriert die freie Zentrale vorübergehend dafür, löst einen Fahrkorbruf aus
und wartet auf P100/Vollduplex. Es gibt keinen externen Telefonanruf. Nach der
Messung wird die ursprüngliche öffentliche Konfiguration vollständig verglichen
und wiederhergestellt. Eine Wiederherstellungsdatei bleibt bei einem Abbruch unter
`%LOCALAPPDATA%/ELENA/acoustic-bench-recovery.json` erhalten; sie darf vor einer
Wiederherstellung nicht durch einen neuen Lauf überschrieben werden.

## Aufbau mit vorhandenem PC/Headset

Die Aufstellung vor Ort braucht Mitwirkung:

1. **Richtung Zentrale → Fahrkorb:** Headsetmikrofon reproduzierbar vor dem
   Fahrkorblautsprecher platzieren. Die bekannte Sequenz wird direkt über RTP
   übertragen; das ausgewählte PC-Mikrofon nimmt die tatsächliche Schallausgabe auf.
2. **Richtung Fahrkorb → Zentrale:** Eine Headsethörmuschel vor dem Fahrkorbmikrofon
   platzieren. Der PC spielt die Sequenz ausschließlich über diese Hörmuschel ab;
   der Empfänger speichert den decodierten RTP-Sprachstrom ohne PC-Wiedergabe.
3. Position, Abstand, Headset, Pegel und Geräteauswahl dokumentieren und beibehalten.
   Das erkannte Sennheiser-DECT-Headset bringt eigene Funklaufzeit und Signalverarbeitung
   ein. Ergebnisse sind eine Messung der gesamten aufgebauten Kette, keine isolierte
   Kalibrierung der Fahrkorbsprechstelle.

Die Software verändert weder Windows-Systemlautstärke noch Gerätemutezustände.
Ein lokaler PC-Loopback ohne den genannten Schallweg prüft keinen Fahrkorblautsprecher
und kein Fahrkorbmikrofon. Für reproduzierbare Pegel-/Frequenzmessungen ist ein
fixierter Koppler beziehungsweise ein separates Messmikrofon mit Referenz sinnvoll.

## Aufruf

Erst Geräte auflisten; Nummern können sich nach erneutem Anschließen ändern:

```powershell
python tools/acoustic_sequence26.py devices
python tools/acoustic_bench26.py downlink --device <Mikrofonnummer> --output tmp/akustik/downlink-01
python tools/acoustic_bench26.py uplink --device <Kopfhörernummer> --output tmp/akustik/uplink-01
```

Die Messung verwendet COM3; ein anderer Port ist mit `--port` wählbar. Jede
Messung benötigt einen neuen Ausgabeordner. `reference.wav`, `recording.wav`,
`comparison.json` und die SIP-Ereignisse bleiben dort erhalten. Das Werkzeug
benötigt dieselben Python-Abhängigkeiten wie die PC-Gegenstelle sowie die lokal
konfigurierte Herkunftsprüfung. Es schreibt kein Firmwareimage.

Für vorhandene Aufnahmen kann der Vergleich separat erfolgen:

```powershell
python tools/acoustic_sequence26.py generate tmp/reference.wav --seconds 10
python tools/acoustic_sequence26.py compare tmp/reference.wav tmp/aufnahme.wav --output tmp/vergleich.json
```

Verglichen werden Ausrichtung, relative Abtaktabweichung, Verstärkung, Übersteuerung
und 20-ms-Fenster mit stark abgesenktem Nutzsignal. Die Driftkorrektur verwendet
mehrere korrelierte Referenzblöcke. Unzureichende Korrelation wird als fehlende
Messausrichtung gemeldet. Die Schwellwerte sind technische Kandidatenfilter,
keine Normgrenzen und keine automatische Sprachfreigabe. Raumfilter, Headset-AGC,
AEC, Rauschen und Aufnahmeaussetzer müssen bei der Zuordnung berücksichtigt werden.

Die Vergleichslogik ist mit künstlicher Verzögerung, Pegeländerung, 200-ms-Ausfall,
Abtaktabweichung und einer unkorrelierten Störaufnahme geprüft. Ein physischer
akustischer Durchlauf wurde ohne positioniertes Headset noch nicht durchgeführt.
Gleichzeitiges Sprechen und Echo-Unterdrückung benötigen danach einen gesonderten
Test mit zwei unabhängigen Nah-/Fernsignalen sowie einen Hörtest natürlicher Sprache.
