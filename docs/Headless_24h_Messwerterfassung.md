# Messwerterfassung direkt auf dem Raspberry Pi

Stand: 16. Dezember 2026. Copyright © 2026 Jörg Harzmann.

Der unabhängige Dienst `elena-soak-observer.service` erfasst einmal pro Minute
System- und Übertragungswerte auf dem Pi. Der Codex-PC kann währenddessen aus sein.
Der Simulator läuft als eigener Dienst weiter; seine Firmware, Konfiguration und
Simulationsläufe werden durch die Installation des Beobachters nicht neu gestartet.

Der ursprüngliche Messbeginn bleibt **16.12.2026, 20:03:58 Uhr Europe/Berlin**.
Das 24-Stunden-Fenster endet am **17.12.2026 um 20:03:58 Uhr**. Die Erfassung
schreibt zusätzlich zehn Minuten Nachlauf bis **20:13:58 Uhr**. Sie endet dann
selbstständig. Die bis zur Übergabe auf dem PC erfassten Messungen werden übernommen.

## Messgrößen und Dateien

Erfasst werden CPU-Zähler, RAM einschließlich Prozess-Höchststand, Temperatur,
SD-I/O, Systemstartkennung, Simulator-PID und Laufzeit, aktive Aufzüge, Puffergröße
und -alter, Bestätigungen, Verlust-/Rückstellungszähler, Konfigurationsvergleich,
Simulationsverzögerungen und die Schreib-/Checkpointdiagnosen.

Unter `/var/lib/elena-soak-observer` liegen geschützt:

- `metadata.json` und `baseline.json`: ursprüngliches Fenster und Ausgangszustand;
- `samples-pc.jsonl`: vollständige PC-Messungen bis zur bestätigten Übergabe;
- `samples-pi.jsonl`: die anschließend direkt auf dem Pi erfassten Werte;
- `observer-identity.json`: Prüfsumme und Kennung des Messprogramms;
- `completion.json`: Abschlusszeit und Zustand, nach dem Ende der Erfassung.

Der jeweils aktuelle Stand liegt während des Dienstbetriebs im RAM-Dateisystem
unter `/run/elena-soak-observer/latest.json`. Am Übergang können PC- und Pi-Werte
zeitlich überlappen; die Auswertung berücksichtigt ihre Herkunft und summiert
kumulative Zähler nicht doppelt.

Der erste Datensatz wird sofort geschrieben, weitere Dateischreibzugriffe werden
für bis zu fünf Messungen gebündelt. Die Live-Statusdatei liegt im RAM. Es gibt
keinen zusätzlichen SD-fsync pro Minute. Bei Dienstende werden die Messdaten
geflusht und synchronisiert. Die Datei ist auf ungefähr 64 MiB begrenzt; ein
Erreichen des Limits wird als Abschlussgrund vermerkt. Das Simulatorjournal bleibt
bei seiner bisherigen FULL-Dauerhaftigkeit. Ein unerwarteter Stromausfall kann
noch gepufferte Beobachtungsdaten verlieren und wird als Unterbrechung bewertet.

## Betrieb prüfen

Über den vorhandenen SSH-Zugang:

```sh
systemctl status elena-soak-observer.service --no-pager
systemctl is-enabled elena-soak-observer.service
sudo python3 -m json.tool /run/elena-soak-observer/latest.json
sudo ls -lh /var/lib/elena-soak-observer
```

Der Dienst ist für den Systemstart aktiviert und wird nach einem Fehler erneut
gestartet. Das ursprüngliche Messende bleibt bestehen. Ein unerwarteter Neustart
des Pi oder Simulators wird dadurch sichtbar; er gilt nicht als kontinuierlicher
24-Stunden-Lauf. Nach planmäßigem Abschluss ist der Messdienst inaktiv und die
Datei `completion.json` vorhanden. Die Messdateien bleiben auf der SD erhalten.

Der Beobachter verwendet ausschließlich lokale GET-Abfragen und lesende
Systemzugriffe. Er läuft mit niedriger CPU-/I/O-Priorität und Schreibrechten für seine eigenen
Messverzeichnisse. Antwortgröße und Logvolumen sind begrenzt. Die Unit fordert
zusätzlich ein Speicherlimit von 48 MiB an; der Speichercontroller dieses Pi
liefert jedoch keinen `MemoryCurrent`-Wert. Ein wirksames hartes Kernel-Limit
ist damit nicht nachgewiesen. Prozessspeicher wird unabhängig davon über
`/proc` gemessen. Die erforderliche lokale
Webanmeldung wird über eine geschützte systemd-Credentialdatei bereitgestellt;
sie erscheint weder in den Messdaten noch im Quellpaket.

## Spätere Auswertung

Der Codex-PC wird erst zum Abholen und Auswerten wieder benötigt. Die geplante
Codex-Auswertung ist für **17.12.2026, 20:30 Uhr Europe/Berlin** eingerichtet und
benötigt einen verfügbaren PC mit Codex und Netzwerkzugriff. Auch bei einer
späteren Auswertung stehen die Messdateien auf dem Pi zur Verfügung.

Die Ende-zu-Ende-Latenzen werden zusätzlich aus dem vollständigen Telemetrie-
bestand der ELENA-Webzentrale berechnet. Die Minutenmessungen allein erfassen
keine vollständige Verteilung kurzer Spitzen. Der Bericht unterscheidet
Serverempfang, lokale Quittierung, Messlücken und die Kontinuität des Laufs.

Quellen des Beobachters: `tools/headless_soak/observer.py` und
`tools/headless_soak/elena-soak-observer.service`. Der Deploy-Einstieg
`tools/deploy_headless_soak.py` führt vor Seiteneffekten den Herkunfts-Guard aus,
legt einen privaten Hashbeleg an und prüft die tatsächlich übertragenen sowie
installierten Programm-/Unit-Dateien. Der bestehende Simulator wird vor und nach
der Installation auf dieselbe PID, Konfiguration, native Binärprüfsumme und alle
Paketdateien geprüft. Private Zugänge und Nachweise bleiben außerhalb des Projekts.

Fünf automatisierte Prüfungen bestanden: Linux-Prozessnamen mit Leerzeichen und
Klammern, Ausschluss von Geheimnissen, ursprüngliches Messende über Wiederanlauf,
Erhaltung einer unvollständigen Dateizeile sowie Verbot von Steuerendpunkten.
