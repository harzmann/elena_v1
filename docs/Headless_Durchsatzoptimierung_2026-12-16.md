# Durchsatzprüfung am Raspberry Pi 1 B

16. Dezember 2026 · Copyright © 2026 Jörg Harzmann.

## Änderung

Headless 1.4.0 überträgt pro Gerät bis zu 64 unveränderte Meldungen in einer
authentifizierten HTTPS-Anfrage. Vier Verbindungen übernehmen die 16 Aufzüge dynamisch und fair. Pro Gerät
arbeitet stets nur ein Sender. ELENA bestätigt Geräte-ID und die vollständige geordnete Liste
der Ereigniskennungen erst nach dem Datenbank-Commit. Verlorene Antworten
führen zur identischen Wiederholung; Deduplizierung verhindert doppelte Einträge.
Ein atomar abgewiesenes Paket wird über die Einzelschnittstelle aufgelöst.

Die lokale Speicherung behält SQLite WAL und `synchronous=FULL`. Bestätigte
Einträge werden über den einen SD-Schreiber zusammen mit neuen Ereignissen in
einer FULL-Transaktion ausgebucht. Die Sender schreiben nicht parallel in SQLite. Checkpoints laufen
über eine separate Verbindung, ohne den Journal-Mutex zu halten. Ein 16-MiB-Schreibcache vermeidet vorzeitiges Auslagern während begrenzter
Transaktionen. Statusanzeige und Sendepakete lesen über eine eigene Verbindung mit 8 MiB Cache
ausschließlich bestätigte Datenbanksnapshots. Der Schreiber begrenzt seine
Transaktionen auf 64 lokale Ereignisse. Bei mehr als 128 noch wartenden
RAM-Ereignissen treten die Sender zugunsten des dauerhaften Schreibens zurück. Indexzugriffe ersetzen wiederholte Vollscans. Die Erfassung vermeidet JSON-Kopien unveränderter
Konfigurationen. Zustandsmeldungen werden weder ausgedünnt noch zusammengeführt.
Die Oberfläche verwendet dasselbe PNG-Logo wie die ELENA-Webzentrale und nennt
die offenen Einträge ausdrücklich „Meldungen offen“.

Die Serververöffentlichung basiert auf einem eingefrorenen Abbild der laufenden
Version 0.16.0 mit der zusätzlichen Sammelschnittstelle (0.16.1). Die bereits
ausgelieferten neun Webdateien wurden unverändert übernommen und nach dem
Deploy vollständig gegen ihren Beleg geprüft. Parallele Änderungen im gemeinsamen
Quellbaum sind nicht Bestandteil dieser Serververöffentlichung.

## Ausgangsstand und Datenerhalt

- 16 laufende simulierte Aufzüge, regelmäßiges Meldeintervall 5 Sekunden.
- 13.194 offene Meldungen, 30.602.476 von 33.554.432 Nutzbytes belegt.
- In einer früheren 56-Sekunden-Messung nur 32 Bestätigungen, während der
  Puffer um 493 Meldungen wuchs: etwa 0,57 Bestätigungen pro Sekunde.
- Keine vom Puffer verworfenen Meldungen, RAM-Verluste oder Rückstellungen.
- Vorübergehende Pause und zusätzliches 60-Sekunden-Intervall schützten den
  Puffer während der ersten Umstellung. Das ursprüngliche Intervall wurde wiederhergestellt.
- Vor jedem Dienstwechsel wurden SQLite und Konfiguration gesichert. Beim ersten
  Wechsel blieben 10.742 offene Meldungen unverändert vorhanden. Ihre Kennungen
  dienen dem unabhängigen Datenbankabgleich nach dem Abbau des Rückstaus.
- Softwareupdates beginnen neue Simulationsläufe. Der alte Fahrgastbestand wird
  nicht als über einen Prozessneustart fortsetzbar ausgegeben; die bereits
  erfassten Zustands- und Personenmeldungen bleiben gespeichert.

Eine Direktmessung auf dem Pi bestätigte 64 Meldungen in 1,53 Sekunden. Diese
Messung prüft die HTTPS-Annahme und ersetzt keine Messung des Gesamtdurchsatzes
einschließlich lokaler SD-Zugriffe.

## Software- und Artefaktprüfung

- 32 Headless-/Protokolltests bestanden, einschließlich aller 16 Geräte,
  Paketgrenzen, Wiederholung, falscher Bestätigungen und Rückstellungen.
- Lastspitze: 1.024 Meldungen über 16 Geräte mit verzögertem Schreiber vollständig
  bestätigt; alle UUIDs erhalten und keine Verluste. Sender starten erst nach
  Abbau der hohen RAM-Warteschlange auf höchstens 128 wartende Ereignisse.
- Drei Tests am finalen ZIP bestanden: native Übersetzung, echter Programmeinstieg
  mit 16 Aufzügen, abrupter Neustart sowie Manipulationsschutz für Web und Bibliothek.
- 148 Tests des aktuellen Backend-Quellbaums bestanden, zwei übersprungen.
- 13 Telemetrie-/Sammeltests am tatsächlich veröffentlichten, eingefrorenen
  Backendstand bestanden; drei neue Sammeltests zusätzlich mit PostgreSQL 17 geprüft.
- Releasepaket, finale HTML-/JS-Dateien und sämtliche Prüfsummen wurden vom privaten
  Artefakt-Gate geprüft. Die auf ARMv6 fertig übersetzte Bibliothek wurde vor
  Installation anhand ihrer eingebetteten Identität und SHA-256 privat belegt.
- Der Server-Deploy prüfte 40 Backenddateien sowie alle neun ausgelieferten Webdateien.
  Private Belege und Gerätezugänge gehören nicht zum öffentlichen Paket.

## Betriebsabnahme

Headless **1.4.0** wurde auf dem physischen Pi 1 B installiert; ELENA verwendet
für die Sammelschnittstelle den kompatiblen Serverstand **0.16.1**.
Alle 16 Aufzüge liefen anschließend wieder. Profil, Zufallsstartwert, Modus,
Erfassungsweg, Gerätezuordnung und Autostart entsprechen exakt der Konfiguration
vor der Optimierung. Das ursprüngliche regelmäßige Intervall von **5 Sekunden**
ist wiederhergestellt.

Der alte Rückstau wurde während der Wartung vollständig abgebaut. Die Simulation
war dabei zwischenzeitlich pausiert und das zusätzliche Meldeintervall reduziert.
Dies ist kein Nachweis, dass die gesamte Aufholphase unter ununterbrochener Vollast
stattfand. Im anschließenden laufenden Betrieb blieben die Queues klein und
bauten zwischenzeitliche Spitzen wieder ab.

| Messung | Ergebnis |
|---|---:|
| Vor der Optimierung bestätigt | etwa 0,57 Meldungen/s |
| Beobachtetes Betriebsfenster nach Optimierung | 75.5 Sekunden |
| In diesem Fenster bestätigt | 829 Meldungen |
| Beobachtete Bestätigungsrate | 10.98 Meldungen/s |
| Offene SD-Einträge in diesem Fenster | 6–126 |
| RAM-Warteschlange in diesem Fenster | 5–101 |
| Webstatus-Antwortzeit im Fenster | 0.062–0.157 s |
| Aktuelle Daten in ELENA nachgewiesen | 16 von 16 Geräten |
| Größtes Messwertalter beim Datenbankabgleich | 6.26 s |
| Letzte lokale Stichprobe: offene SD-Einträge / RAM-Ereignisse | 15 / 169 |
| Alter des ältesten lokalen SD-Eintrags in dieser Stichprobe | 11.99 s |
| Verworfene SD-Meldungen / RAM-Verluste / Rückstellungen | 0 / 0 / 0 |

Die gemessene Betriebsrate ist durch den tatsächlich erzeugten Verkehr begrenzt;
sie ist keine zugesagte maximale Kapazität. Im weiteren Verlauf wurden auch
kurzzeitige Puffer-/Quittierungsspitzen bis **44 Sekunden** beobachtet. Danach
fiel die Anzeige wieder auf wenige aktuelle Einträge zurück, beispielsweise
14 Einträge mit rund einer Sekunde Alter im gespeicherten Browserbild.
Eine harte maximale Übertragungszeit wird daher nicht behauptet.

**Unabhängiger Datenerhalt:** Alle **10.742** beim ersten Dienstwechsel noch
offenen Ereigniskennungen wurden anschließend in der ELENA-Datenbank gefunden.
Es fehlte **keine** dieser Kennungen. Es wurden weder gespeicherte Zustandsfolgen
ausgedünnt noch Meldungen zur bloßen Beschleunigung des Puffers gelöscht.

Alle drei vom Pi ausgelieferten Webdateien wurden bytegenau gegen das finale
ZIP geprüft. Das Logo entspricht per SHA-256 dem tatsächlich von ELENA
bereitgestellten PNG. Die Flottenansicht wurde im Browser geprüft; auf 390 Pixel
Breite gab es weder horizontalen Seitenüberlauf noch abgeschnittene Meldungszahlen.
Der Screenshot liegt in der Chat-Ausgabe. Entwicklungs-Testcontainer wurden beendet.

Offen bleiben ein realer 24-Stunden-Dauerlauf und die Langzeitbelastung der
konkreten SD-Karte. Es wird keine harte 20-ms-Taktgarantie auf dem Pi 1 B erklärt.
