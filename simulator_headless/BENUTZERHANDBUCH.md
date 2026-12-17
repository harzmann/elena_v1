# Bedienung und Simulationsparameter

ELENA Headless 1.5.0 · Copyright © 2026 Jörg Harzmann

## Flottenansicht

16 Karten zeigen je Aufzug Zustand, Etage, Ziel, Personen im Fahrkorb, Last,
Fahrtenzahl, Verbindungszustand und noch offene Übertragungen. Auswahl einer Karte
öffnet deren Detailansicht mit Schacht, animierten Türen, Lastbalken und Personen.
Über **Einstellungen öffnen** gelangst du auf eine eigene, breite Konfigurationsseite.
Sie zeigt die Felder auf größeren Bildschirmen zweispaltig und auf schmalen Displays
untereinander. Oben kannst du direkt einen anderen Aufzug auswählen oder zur
Flottenübersicht zurückkehren. Die Einstellungen liegen damit außerhalb der schmalen
Liveansicht; Auswahltexte und die Erläuterungen zur Zeitbasis werden vollständig angezeigt.
Der Schacht hat einen schwarzen 1-Pixel-Rand. Die seitlichen Symbole zeigen
Aufwärtsrufe, Abwärtsrufe und Kabinenziele; darunter steht die Warteschlangenlänge.

Die Liveanzeige wird einmal pro Sekunde aktualisiert. Der Browser interpoliert
Fahrkorb- und Türanimationen; diese Darstellung ist keine zusätzliche Messquelle.
Bei Verbindungsabbruch wird die Anzeige ausdrücklich als veraltet gekennzeichnet.
Die Simulationsphysik läuft unabhängig davon in 20-ms-Schritten auf dem Pi.

Die Kopfzeile zeigt aktive Simulationen, beförderte Personen, Ausfallpuffer und
Zeitstatus. Fußzeile: Bestätigungen, verworfene Meldungen, freier Datenträgerspeicher,
verpasste Takte und maximale Verspätung. Verpasste Takte zeigen eine Überlastung
des Dienstes beziehungsweise Betriebssystems an. Aufholen ist begrenzt; ein starker
Zeitversatz erzeugt keine plötzliche Welle nachgeholter Personenankünfte.

## Start, Pause, Beenden

Start beginnt einen gestoppten Lauf. Pause friert Bewegung, Türen, Personen und
monotone Simulationszeit dieses Aufzugs ein. Fortsetzen setzt denselben Lauf fort.
Beenden setzt den Lauf zurück und leert Personen und Rufe. Bereits gespeicherte
Übertragungen und die begrenzte lokale Historie werden nicht gelöscht.
Die Flottenbefehle wirken auf alle 16 Aufzüge. Ein Dienstneustart stellt Personen
eines unterbrochenen Laufs nicht wieder her; er beginnt neue Läufe mit neuen Kennungen.

## Konfiguration im Browser

Je Aufzug: Name, Modus, Verkehrsprofil, Zeitbasis, Auslastung, Zufallsstartwert,
Autostart, ELENA-Geräte-ID und Gerätetoken. Änderungen werden sofort für den
gestoppten Aufzug und dauerhaft für den nächsten Dienststart gespeichert.
Bei laufendem Aufzug sind die Felder gesperrt. Die Schaltfläche **Simulation beenden**
auf der Konfigurationsseite beendet nur diesen Aufzug und gibt die Felder frei;
die übrigen Aufzüge laufen weiter. Zum Übernehmen **Einstellungen speichern** wählen.
Ein leeres Tokenfeld behält das bestehende Token. Eine leere Geräte-ID entfernt
die Zuordnung nur, wenn dafür keine Meldungen mehr ausstehen.

Serverweit: ELENA-HTTPS-Adresse und regelmäßiger Übertragungsabstand von 1–60 Sekunden.
Zustandswechsel werden zusätzlich erfasst. Eine Server- oder Gerätezuordnung mit
noch offenen Meldungen ist gesperrt, damit alte Daten nicht einem anderen Gerät
oder Server zugeschrieben werden. Ein Token kann für dieselbe Geräte-ID erneuert werden.

Default: Personen, Gemischt, Tagesverlauf, Normal, Autostart. Jeder Aufzug hat
einen eigenen Startwert. Identische Startwerte und gleiche Bedingungen erlauben
vergleichbare Läufe; Netz- und Browserereignisse bestimmen die Fahrentscheidungen nicht.

## Betriebsarten

Normal erzeugt die bisherigen automatischen Rufe. Demo verwendet die bisherige
Demonstrationslogik einschließlich automatischer Fehler. Manuell wartet auf
Kabinentasten aus den Testfunktionen. Personen verwendet ausschließlich Außenrufe
virtueller Personen und deren spätere Kabinentastenbetätigung.

## Personenbetrieb und Steuerung

Je Aufzug ein unabhängiger Personenpool mit maximal 128 aktiven Personen.
Eine Person kommt an, drückt eine richtungsbezogene Außenruftaste, wartet, steigt
ein und betätigt erst danach ihre Kabinentaste. Der Dispatcher kennt das private
Ziel vorher nicht. EG erlaubt nur Aufwärtsrufe, Etage 4 nur Abwärtsrufe.

Richtungssensitive Vollsammelsteuerung: passende Rufe werden entlang der Fahrt
bedient; Gegenrichtungsrufe bleiben gespeichert. Im Leerlauf entscheidet der
älteste Außenruf über die Abholung. Anfahrt und angekündigte Bedienrichtung sind
getrennt. Es gibt im Personenmodus keine zufälligen Kabinenziele, Leerfahrten ohne
Anforderung oder automatische Rückkehr zum EG.

Vor dem Einstieg steigen Personen aus. Wartende Personen steigen richtungspassend
in Ankunftsreihenfolge ein. Noch rechtzeitig erreichbare Zwischenrufe werden unter
Beachtung des Bremswegs aufgenommen. Zu späte Rufe bleiben gespeichert.

| Parameter | Wert |
|---|---|
| Haltestellen | EG, 1, 2, 3, 4; je 3 m Abstand |
| Nenngeschwindigkeit / Beschleunigung | 1 m/s / 0,65 m/s² |
| Kapazität | 8 Personen, 630 kg Nennlast |
| Gewicht je Person | 55–95 kg |
| Kabinentastendruck nach Einstieg | 0,5–2 Sekunden |
| Passage durch die Tür | 0,8–1,6 Sekunden je Person |
| Mindestöffnungszeit | 4,5 Sekunden |
| Schließfreigabe | Frühestens 1,5 Sekunden nach letzter Passage bzw. Zielwahl |
| Zulaufbegrenzung | Nach 10 Sekunden keine neue Einstiegspassage; laufende Passage endet |
| Überlast | Keine Abfahrt; zuletzt eingestiegene Person tritt nach 2 Sekunden zurück |

Die Last stammt aus den tatsächlich eingestiegenen Personen. Volle Kabinen
überspringen reine Außenrufhalte, bedienen aber Kabinenziele. Zurückbleibende
Personen melden ihren Richtungsruf erneut an. Es wird nicht während einer Passage
geschlossen und nicht mit offener Tür gefahren.

## Verkehrsprofile

Ankunftsabstände folgen einem Poisson-Modell. Ruhig, Normal und Stark entsprechen
30, 120 und 360 Personen pro Stunde und Aufzug vor Anwendung der Tagesfaktoren.

Im Dauerbetrieb gelten für alle Profile 40 % Eingang vom EG, 40 % Ausgang zum EG
und 20 % Zwischenetagenverkehr. Der Dauerbetrieb benötigt keine gültige Uhrzeit.

Im Tagesbetrieb gilt Europe/Berlin mit Sommerzeit:

| Zeitraum | Uhrzeit | Ratenfaktor |
|---|---|---|
| Morgen | 06–10 Uhr | 2 |
| Tag | 10–16 Uhr | 1 |
| Abend | 16–22 Uhr | 2 |
| Nacht | 22–06 Uhr | 0,05 |

Wohnhaus: morgens 80 % Ausgang und abends 80 % Eingang. Büro umgekehrt.
Der jeweilige Rest wird gleichmäßig auf die beiden anderen Verkehrsarten verteilt.
Außerhalb dieser Spitzen gilt 40/40/20, ebenso für Gemischt. Büro erhält samstags
und sonntags zusätzlich Faktor 0,1. Etagen innerhalb der Verkehrsart werden
gleichverteilt gewählt; Start und Ziel sind immer verschieden.

Ohne bestätigte Systemzeit erzeugt der Tagesbetrieb keine neuen Personen und
zeigt **WARTE AUF UHRZEIT**. NTP-Korrekturen verändern nicht die monotone Zeit
für Warte-, Tür- und Fahrabläufe; verpasste Ankünfte werden nicht nachgeholt.

## Fehler- und Testfunktionen

Bewusst auslösbar: Lichtschranke, Überlast, Not-Halt, Stromausfall, Brandfahrt,
Inspektion, Wartung, Türfehler und Sicherheitskreis. Quittierung folgt den
Verriegelungen des vorhandenen Kerns; ein fahrender Aufzug lässt sich nicht durch
Quittieren sprunghaft zurücksetzen. Der Personenmodus injiziert keine automatischen
Demo-Fehler. Manuelle Kabinentasten sind nur im Modus Manuell verfügbar.

## Speicherung und ELENA

Alle eingerichteten Geräte verwenden die vorhandene Schnittstelle
`POST /api/v1/ingest/telemetry`, Gerätetoken und `X-ELENA-Device-Id`.
Die UUID eines Ereignisses, Lauf-/Bootkennung, Sequenz und Messzeit bleiben bei
Wiederholungen unverändert. Erst HTTP 200/201 mit `accepted: true` gibt den lokalen
Eintrag frei; eine verlorene Antwort führt zu einer Wiederholung derselben Meldung.
ELENA erkennt deren Duplikat. Ein neuer Lauf erhält eine neue Zählerepoche.
Auch Beenden trennt den zurückgesetzten Fahrtenzähler durch eine neue Epoche ab.
Pause wird an ELENA als `PAUSE` mit Geschwindigkeit null gemeldet, Beenden als
`GESTOPPT`. Die intern eingefrorene Fahrgeschwindigkeit bleibt für das Fortsetzen erhalten.

Übertragen: Zustand, Etage, Ziel, Position, Geschwindigkeit, Türstellung,
tatsächliche Last, Fahrten, Fehler, Verlustzähler und Firmwareversion.
Individuelle Personenereignisse bleiben außerhalb der Telemetrie. Sie sind lokal als Personen-CSV abrufbar.

SQLite arbeitet mit WAL und synchronisierten Transaktionen. **Bereits abgeschlossene
Transaktionen überstehen Prozessneustarts.** Die kurze RAM-Schreibwarteschlange kann
bei abruptem Stromausfall noch nicht gespeicherte Datensätze verlieren. Der Writer
bündelt Schreibzugriffe für ungefähr 200 ms; langsame SD-Karten können die Wartezeit
verlängern. Schreibfehler und überfüllte Warteschlangen sind in der Diagnose sichtbar.

Der Ausfallpuffer ist auf 32 MiB Meldungs-Nutzdaten und 65.536 Einträge begrenzt.
Bei Überlauf wird der älteste Eintrag verworfen und gezählt. Ausschließlich 16
regelmäßige Meldungen pro Sekunde würden die Eintragsgrenze nach etwa 68 Minuten
erreichen; Byte-Grenze und zusätzliche Zustandswechsel verkürzen dies. Die
Weboberfläche zeigt den tatsächlichen Füllstand. Bei nicht eingerichteter Geräte-ID
werden Zustände nur in der lokalen Historie gespeichert und später nicht einem
beliebigen ELENA-Gerät nachträglich zugeordnet.

Die lokale Historie wird bei 16 MiB Nutzdaten rotiert. Zustands-CSV und Personen-CSV
sind deshalb Ausschnitte der jüngsten Historie. Ausstehende Übertragungen liegen
separat und werden durch diese Rotation nicht gelöscht. Für langfristige Archive
gelten die Speicher- und Aufbewahrungseinstellungen der ELENA-Webzentrale.


## Quellen, Emulatoren und reale Erfassung

Jeder der 16 Aufzüge hat eine eigene Quelle und Geräteidentität. Es gibt vier
Erfassungswege: direct, modbus_tcp, bacnet_ip und canopen_lift. Modbus und BACnet
laufen über echte lokale TCP-/UDP-Verbindungen. CAN verwendet Linux SocketCAN.
Die Emulatoren erhalten Zustände des unveränderten Fahrphysik-/Personenkerns;
die Adapter lesen ausschließlich deren Protokollausgaben. Bei einem Ausfall
werden keine Werte aus dem Simulationskern als Ersatz eingesetzt.

In der Konfigurationsseite stehen Quelltyp, Protokoll, Adresse, Abfrageintervall,
Veraltet-Schwelle, Zuordnungsprofil und dessen Revision. Änderungen sind nur bei
beendetem Betrieb möglich. Die angezeigten Messwerte und letzten Protokollframes
helfen beim Abgleich mit dem simulierten Zustand. Reale Quellen zeigen keine
erfundene Personenzahl oder ein aus dem Simulator übernommenes Fahrtziel.

Die eigenen Referenzemulatoren bilden einen begrenzten lesbaren Ausschnitt ab.
Sie sind keine Nachbildung einer bestimmten Herstellersteuerung und keine
zertifizierte vollständige BACnet- oder CANopen-Lift-Steuerung. Die Zuordnung
zu einer realen Steuerung muss auf deren tatsächlich freigegebener Schnittstelle
geprüft werden; ein bloßer Wechsel der IP-Adresse genügt nicht.

Testfunktionen der Emulatoren: Verbindung unterbrechen, Werte einfrieren und
ungültiger Türwert. Ungültige Werte werden verworfen und als invalid markiert;
fehlende Punkte als unknown. Nach der Veraltet-Schwelle werden alte Werte
stale. Ein eingefrorener, aber weiter erfolgreich gelesener Quellwert lässt
sich ohne eigenen Quellzeitstempel nicht sicher von einem unveränderten realen
Zustand unterscheiden. Reale Quellen bieten diese Fehlerinjektion nicht an.

## Einheitliche Telemetrie V2

Alle Wege senden HTTPS an dieselbe ELENA-Schnittstelle. schema_version ist 2;
Ereignis-ID, Bootkennung, Sequenz und Messzeit bleiben auch beim Nachsenden
unverändert. acquisition kennzeichnet Protokoll, Ursprung, Profil, Revision und
Verbindung. points enthält Qualität, Erfassungsmethode, Messzeit und Alter je
Datenpunkt. Simulierte und wiedergegebene Daten bleiben als simuliert markiert,
auch wenn sie über ein echtes Protokoll gelesen werden.

Türzustände, Richtung, Bewegungsinformation und getrennte Ruflisten ergänzen
Position, Last und Fehler. Fehlende Messwerte werden ausgelassen. Die Webzentrale
übernimmt veraltete, ungültige oder unbekannte Messwerte nicht in ihre aktuellen
Werte oder die Fahrtauswertung; die ursprünglichen Werte bleiben intern zur
Diagnose erhalten. Eine Kommunikationsstörung erzeugt keinen erfundenen
Aufzugsfehler. Zählerauflösung und Zählerepoche verhindern scheinbare Fahrten bei
Zählerwechseln. Die auswertbare Genauigkeit bleibt durch die Quelle begrenzt.

V1 bleibt am Server gültig, auch ohne explizites schema_version-Feld. Bereits
gepufferte V1-Datensätze behalten ihr ursprüngliches Format. Eine neue V2-Meldung
wird nicht automatisch in V1 umgewandelt; fehlende V2-Unterstützung hält die
Übertragung an und lässt den lokalen Puffer sichtbar anwachsen.

HTTP 400, 409 oder 422 stellen Meldungen dauerhaft zur Prüfung zurück, ohne sie
als bestätigt zu zählen. Die Diagnose zeigt die Anzahl; Erneut übertragen stellt
dieselben Meldungen unverändert in den Puffer. Maximal 1.024 solcher Meldungen und
die konfigurierte Historien-Nutzdatengrenze sind vorgesehen. Ist dieser Bereich
voll, bleibt die Meldung im normalen Puffer. Vor Wechsel von Geräte-ID oder Server
müssen auch diese Meldungen geklärt sein. Netzwerk-/TLS-Fehler werden automatisch
mit begrenztem Wiederholungsabstand erneut versucht.

Die umfangreicheren V2-Meldungen erreichen die Byte-Grenze früher als V1.
Die Pufferanzeige ist maßgeblich; die Eintragsobergrenze bedeutet keine garantierte
Ausfalldauer. Die Nutzdatengrenzen schließen SQLite-Seiten und Indizes nicht ein.


## Sammelübertragung und Puffer ab Version 1.4.0

Die Zahl **Ausfallpuffer** ist die Anzahl dauerhaft gespeicherter Telemetriemeldungen,
die noch nicht lokal als bestätigt ausgebucht wurden.
Sie können bereits in ELENA gespeichert sein, während eine Quittierung wiederholt
oder gerade auf der SD festgeschrieben wird. **Meldungen offen** auf einer
Aufzugskachel zählt ausschließlich die Meldungen dieses Aufzugs, keine offenen
Fahrtrufe oder Türen. Der Puffer kann auch bei bestehender Verbindung wachsen,
wenn mehr Meldungen entstehen als bestätigt werden. Zusätzlich werden Nutzbytes,
Byte-Grenze und das Alter der ältesten Meldung angezeigt. Zur Prüfung zurückgestellte
Meldungen erscheinen separat in der Diagnose und sind nicht als zugestellt gezählt.

Vier unabhängige HTTPS-Verbindungen bedienen dynamisch alle 16 Aufzüge.
Pro Gerät arbeitet stets nur ein Sender. Die Auswahl erfolgt reihum; Aufzüge
mit großem Rückstau binden keine feste Gruppe. Jeder Aufzug erhält
pro Runde höchstens 64 seiner ältesten Meldungen, begrenzt auf etwa 256 KiB
Nutzdaten. So bleibt die Reihenfolge innerhalb eines Geräts erhalten; eine gestörte
Verbindung hält die anderen Gruppen nicht an. Es gibt keine Zusammenfassung oder
Löschung wichtiger Zustandswechsel zugunsten eines einzelnen aktuellen Zustands.

Die Gegenstelle muss die Sammelschnittstelle über `ingest/capabilities` anbieten.
Ältere V2-Server werden weiterhin mit Einzelmeldungen bedient. Bereits gepufferte
V1-Meldungen verwenden unverändert die Einzelschnittstelle. Eine Sammelantwort
muss Geräte-ID und sämtliche Ereigniskennungen in derselben Reihenfolge bestätigen.
Erst danach löscht SQLite genau diese Einträge in einer dauerhaften Transaktion.
Bei Verbindungsabbruch bleibt das ganze Paket zur Wiederholung erhalten; ELENA
verhindert eine doppelte Speicherung anhand der unveränderten Ereigniskennungen.

Ein ungültiges Sammelpaket wird atomar abgewiesen. Anschließend wird die erste
Meldung einzeln geprüft, sodass nur ein tatsächlich abgewiesener Datensatz in den
Prüfbereich gelangt. Reguläre Zustandsänderungen werden weiterhin sofort erfasst;
das Meldeintervall betrifft zusätzliche regelmäßige Meldungen. Bei lange andauerndem
Ausfall bleiben die vorhandenen Speichergrenzen und Überlaufzähler maßgeblich.
Ein Softwareupdate startet neue Simulationsläufe; gespeicherte Meldungen alter
Läufe behalten ihre bisherigen Kennungen und werden vollständig nachgesendet.


SQLite bestätigt Schreibtransaktionen weiterhin mit `synchronous=FULL`.
Bestätigungen laufen über denselben Schreiber wie neue Ereignisse und werden
in einer gemeinsamen FULL-Transaktion gespeichert. Die Sender löschen nicht selbst.
Ein Aufzug wird erst nach diesem lokalen Commit wieder für einen Sender freigegeben. Das
Zurückschreiben des WAL-Journals in die Datenbank erfolgt im Hintergrund über
eine eigene Verbindung. Ab Version 1.5.0 koordiniert ein kurzes Wartungsfenster
Schreiber und Leser, damit SQLite das Journal anschließend tatsächlich wiederverwenden kann.
Währenddessen können Lese- und Schreibzugriffe kurz warten. CSV-Downloads dürfen den Checkpoint aufschieben;
SQLite-Dateien und WAL benötigen zusätzlich Platz neben den angezeigten Nutzbytes.
Die internen Übertragungszeiten sind angemeldet unter `/api/transport` abrufbar.

Die Statusanzeige liest einen eigenen konsistenten Datenbanksnapshot und wartet
nicht auf den Schreib-Mutex. Der SQLite-Schreibcache umfasst 16 MiB; dies liegt
innerhalb der gemessenen RAM-Reserve des Pi 1 B mit 256 MiB.

Auch Sendepakete lesen ausschließlich bestätigte Daten über die Leseverbindung
mit 8 MiB Cache. Der Schreiber verarbeitet höchstens 64 lokale Ereignisse pro
Transaktion. Dadurch muss die Nachsendung nicht auf große Schreibblöcke warten.

Bei mehr als 128 noch nicht gespeicherten RAM-Ereignissen erhält der Schreiber
Vorrang. Sender warten vor dem nächsten Paket auf den Abbau dieser Warteschlange.
Bereits erhaltene Bestätigungen darf der Schreiber zusammen mit neuen Ereignissen
speichern; sie geben Kapazität frei, bevor neue Puffereinträge angelegt werden. Dadurch verdrängt die
Nachsendung nach einem Ausfall nicht das dauerhafte Speichern neuer Zustände.


## Ergänzungen in 1.5.0: Verzögerungen und Liveanimation

Die Schachtansicht liest den ausgewählten simulierten Aufzug unabhängig vom
Sendeintervall etwa fünfmal pro Sekunde direkt aus dem Modell. Der Browser
interpoliert zwischen diesen Positionen und Türöffnungen; er berechnet keine
zukünftige Fahrt. Bei Pause bleibt das Modell stehen, bei ausbleibenden Antworten
bleibt der letzte Stand mit einem Hinweis sichtbar. Andere Aufzüge und
Übertragungsdiagnosen werden weiterhin ungefähr einmal pro Sekunde aktualisiert.
Ausgeblendete Browserfenster reduzieren die Abfragerate. Die Einstellung zur
reduzierten Bewegung des Browsers wird berücksichtigt. Die Liveabfrage erzeugt
keine zusätzlichen Log- oder Telemetriemeldungen. Reale Erfassungsquellen erhalten
keine Simulationsersatzwerte.

Der Ausfallpuffer zählt dauerhaft gespeicherte, noch nicht lokal quittierte
Zustandsmeldungen. Darunter können bereits von ELENA gespeicherte Meldungen sein,
deren lokale Löschbestätigung gerade noch auf den nächsten Commit wartet.
Das angezeigte Alter ist deshalb keine Messung der reinen Netzlaufzeit. Zusätzlich
können neue Meldungen kurz in der RAM-Schreibwarteschlange liegen.

Das interne SQLite-Schreibjournal wird bei Bedarf in einem koordinierten
Checkpoint verkleinert. Das verhindert sein unbegrenztes Anwachsen bei laufender
Simulation. Lang laufende CSV-Downloads können die Freigabe verzögern; dabei
werden keine unbestätigten Meldungen gelöscht. Neue Nutzdaten werden verlustfrei
komprimiert gespeichert und vor Versand bzw. CSV-Export vollständig rekonstruiert.
Bestehende unkomprimierte Daten werden weiterhin gelesen; IDs, Zeitstempel und
Reihenfolge bleiben erhalten. Die Speichergrenzen zählen weiterhin die logischen
unkomprimierten Daten. SQLite verwendet weiterhin WAL und synchronous=FULL.

Die gemischte lokale Journalablage benötigt Version 1.5.0 oder neuer. Ältere
Programmversionen können komprimierte Einträge nicht lesen. Ein Rückwechsel darf
nur mit einer zuvor gesicherten passenden Datenbank erfolgen; aktuelle noch nicht
übertragene Meldungen müssen vorher mit der neuen Version gesichert werden.
Diagnosen zu HTTPS, lokalem Commit und Checkpoint stehen angemeldeten Benutzern
unter `/api/transport` zur Verfügung.

Ab Version 1.5.2 erfolgt der koordinierte Checkpoint ab 4 MiB WAL. Das reduziert
häufige SD-Synchronisationen; die Prüfung erfolgt weiterhin ungefähr alle zwei
Sekunden. Ein gerade laufender Schreibblock kann die Schwelle kurz überschreiten.
Die Schreibbündelung bleibt bei 200 ms und höchstens 64 lokalen Ereignissen.

## Sniffer und Service-WLAN ab 1.6.0

Der Menüpunkt **Sniffer** integriert den empfangenden Zweiport-Monitor für die
diDatatracker-Teststellung mit HEX/ASCII, Aufnahmen und CSV/TSV-Export.
**Service-AP** zeigt den USB-WLAN-Status. Einrichtung des RT3070-Access-Points,
Anschlüsse und Grenzen stehen in **[SNIFFER.md](SNIFFER.md)**.
