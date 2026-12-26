# RS232: Unbekannte Parameter und lötfreier Empfangsabgriff

Version 0.1 · 16. Dezember 2026 · Copyright © 2026 Jörg Harzmann.

Ergänzung zum [Pi-Sniffer-Plan](PLAN_Sniffer_Integration_Pi_Simulation_Lab.md).
Die Softwarefunktionen zur Parametersuche sind ein Entwicklungsvorschlag.
Die Verdrahtung unten beschreibt einen bedingten Prüfstandsaufbau, keinen
ungeprüft anschließbaren Universaladapter für beliebige Aufzugssteuerungen.

## 1. Was bei unbekannten RS232-Parametern möglich ist

Vor einer normalen Aufnahme werden Baudrate, Datenbits, Parität und Stopbits
benötigt, beispielsweise 9600 Baud, 8 Datenbits, keine Parität und ein Stopbit
(`9600 8N1`). Zusätzlich müssen elektrische Schnittstelle, Pinbelegung und
Signalbezug feststehen. Eine DB9-Buchse allein beweist weder RS232-Pegel noch eine
Standardbelegung.

Die vorhandenen FTDI-Adapter wandeln den eingehenden Bitstrom mit der eingestellten
UART-Konfiguration in Bytes um. Sie liefern keinen vollständigen Verlauf der
Leitungsspannung oder aller Flanken. Mit falschen Einstellungen empfangene Bytes
können deshalb nicht später beliebig mit anderen Baudraten neu dekodiert werden.
„Rohdaten“ meint bei dieser Hardware die vom UART gelieferten Bytes unter den
protokollierten Einstellungen, nicht eine unabhängige Signalaufzeichnung.

### Vorgesehener Ablauf im Sniffer

1. Herstellerunterlagen, bekanntes Serviceprogramm oder ablesbare Einstellungen
   der vorhandenen Teilnehmer als erste Quelle verwenden.
2. Sind diese nicht verfügbar, einen ausdrücklich ausgewählten Suchmodus starten.
   Dieser hört ausschließlich zu und sendet keine Erkennungsbefehle.
3. Kandidaten nacheinander an den Empfangskanälen testen, zum Beispiel die für die
   Anlage plausiblen Baudraten und Formate 8N1, 8E1, 8O1 oder 7E1.
4. Wiederkehrende Telegrammstruktur, bekannte Kennungen, plausible Längen und
   gültige Protokollprüfsummen bewerten. Druckbare Zeichen allein reichen bei
   unbekanntem Binärverkehr nicht als Nachweis.
5. Verfügbare Treiber-Fehlerindikatoren berücksichtigen; nicht verfügbare
   Paritäts-/Framingzähler als unbekannt kennzeichnen.
6. Kandidaten mit Bewertung anzeigen. Bei Mehrdeutigkeit bleiben die Einstellungen
   „unbestätigt“. Ohne Verkehr lautet der Zustand „Warte auf Daten“.
7. Nach Bestätigung eine neue Aufnahmesitzung mit festgehaltenen Parametern starten.

Während einer sequenziellen Suche wird nicht der gesamte Verkehr unter allen
Einstellungen gleichzeitig korrekt erfasst. Parameterwechsel erhalten eigene
Abschnitts-/Lückenmarkierungen. Die Suchphase ist keine zugesagte vollständige
Aufzeichnung. Auch Parität und Stopbitzahl sind anhand beliebiger Daten nicht
immer eindeutig bestimmbar.

Für eine belastbare Messung unbekannter Übertragungsraten wird der tatsächliche
Signalverlauf mit einem geeigneten Oszilloskop oder einem Logikanalysator mit
RS232-tauglichem Eingang beziehungsweise geeignetem Pegelwandler aufgenommen.
Die Dauer eines einzelnen Bits beträgt beispielsweise bei 9600 Baud etwa 104,2 µs
und bei 115200 Baud etwa 8,68 µs. Beobachtete Pulsbreiten können mehrere Bits
umfassen; der kürzeste sichtbare Puls ist nicht in jedem Mitschnitt genau ein Bit.
Auch etablierte Autobaud-Verfahren haben entsprechende Grenzen.
[Saleae zur Autobaud-Erkennung](https://new.saleae.com/support/protocol-analyzers/analyzer-user-guides/using-async-serial)

Übliche 3,3-/5-V-Logikanalysatoren werden nicht direkt an RS232-Pegel angeschlossen.

## 2. Bedeutung von Empfangs-TAP

Ein Empfangs-TAP ist hier ein Messabgriff an einer bestehenden Verbindung. Er
führt die beiden Datenrichtungen zusätzlich an zwei Empfänger. Die eigentliche
Verbindung läuft direkt weiter; der Pi ist kein weiterleitender Teilnehmer und
muss die Daten nicht erst empfangen und wieder aussenden.

```text
Gerät A TX ─────────────────────────── Gerät B RX
                    │
                    └── Abgriff ── FTDI A RXD

Gerät B TX ─────────────────────────── Gerät A RX
                    │
                    └── Abgriff ── FTDI B RXD
```

„TAP“ bezeichnet dabei die Funktion und nicht automatisch ein zusätzliches
intelligentes Bauteil. Eine einfache Drahtabzweigung und ein hochohmiger,
gepufferter bzw. isolierter Messadapter haben elektrisch unterschiedliche
Eigenschaften.

## 3. Lötfreier Prüfstandsaufbau: Material

Für einen zusätzlichen DB9-Zwischenadapter vor dem vorhandenen Kabel:

| Anzahl | Bauteil | Auswahlkriterium |
|---|---|---|
| 1 | DB9-Stecker auf Schraubklemmen | Alle neun Pins einzeln zugänglich, klare Nummerierung |
| 1 | DB9-Buchse auf Schraubklemmen | Alle neun Pins einzeln zugänglich, passend zum Zwischenstecker |
| 2 | DB9-Buchse auf Schraubklemmen für die FTDI-Stecker | Pin 2 und 5 eindeutig zugänglich |
| 2 | Kleine geeignete Dreiwege-Verbindungsklemmen | Je ein zusätzlicher Abzweig von Datenleitung 2 bzw. 3 |
| 1 | Geeignete Mehrwege-Verbindungsklemme | Gemeinsamer geprüfter Signalbezug mit zwei Empfangszweigen |
| nach Bedarf | Kurze isolierte Litzen und geeignete Aderabschlüsse | Passend zu Klemmen und Leitungsquerschnitt |
| 1 | Isolierendes Gehäuse mit Zugentlastung | Berührungsschutz und mechanisch feste Leitungen |

Ein fertiger DB9-Male/Female-Durchgangs-Breakout mit zugänglichen Abgriffen kann
die ersten beiden Adapter ersetzen. Er muss die benötigten Kontakte unverändert
durchführen. Ein Adapter mit nur drei herausgeführten Kontakten reicht nicht
zum Aufbau einer vollständigen neunpoligen Durchgangsstrecke mit Handshake.
Ein gewöhnlicher voll beschalteter Y-Verteiler zu zwei USB-Adaptern ist kein
geeigneter Ersatz.

Solche lötfreien, vollständig herausgeführten DB9-Schraubklemmenplatinen sind
beispielsweise beim [Hersteller Winford beschrieben](https://www.winford.com/products/brksd9.php).
Die genaue Bauform wird passend zu den vorhandenen Steckern ausgewählt.

## 4. Verdrahtung des Zwischenadapters

Der zusätzliche Zwischenadapter wird **1:1** aufgebaut: Pin 1 zu Pin 1 bis Pin 9
zu Pin 9. Ein bereits vorhandenes, eventuell gekreuztes Kabel bleibt unverändert
an seinem Platz. Diese 1:1-Anweisung gilt für den neu eingefügten Zwischenadapter,
nicht für den ungeprüften Ersatz eines bisherigen Nullmodem- oder Spezialkabels.
Die vorhandene Schirmführung wird entsprechend der Ausgangsverbindung erhalten;
Gehäuseschirm und Signalmasse werden nicht ohne Prüfung gleichgesetzt.

Die nachfolgende Tabelle gilt ausschließlich, wenn an diesem Abgriffspunkt die
geprüfte Standard-DTE-Belegung vorliegt: Pin 3 ist dessen Sendedatenleitung,
Pin 2 dessen Empfangsdatenleitung und Pin 5 die Signalmasse.

| Abgriff am Durchgangsadapter | Empfangszweig |
|---|---|
| Leitung an Pin 3 | FTDI A: ausschließlich Pin 2, RXD |
| Leitung an Pin 2 | FTDI B: ausschließlich Pin 2, RXD |
| Geprüfter Signalbezug an Pin 5 | FTDI A Pin 5 und FTDI B Pin 5 |

Beide Datenleitungen bleiben voneinander getrennt. Nur ihre jeweiligen Empfänger
werden parallel angefügt. Die Bezeichnung Richtung A/B wird nach Prüfung der
tatsächlichen Sender vergeben.

Auf beiden FTDI-Zweigen bleiben **sämtliche übrigen Kontakte unverbunden**.
Insbesondere gelangen Pin 3 (TXD), Pin 4 (DTR) und Pin 7 (RTS) nicht zur Anlage.
Eine Softwareeinstellung allein verhindert mögliche Ausgangsänderungen beim
Portöffnen oder Neustart nicht zuverlässig. Die Pinbelegung der FTDI-Adapter ist
im [FTDI-Datenblatt](https://ftdichip.com/wp-content/uploads/2023/07/DS_UC232R.pdf) dokumentiert.

Nicht nach einem vermeintlichen Links-/Rechtsbild verdrahten: Steckerseite,
Buchsenseite und Rückansicht sind leicht zu verwechseln. Die aufgedruckten
Kontaktnummern und eine Durchgangsprüfung sind maßgeblich.

## 5. Prüfungen vor dem Anschluss

1. Elektrische Schnittstelle und Gerätebelegung anhand der Unterlagen klären.
2. Spannungsfrei am fertigen Adapter sämtliche Durchgangsverbindungen, Kurzschlüsse,
   Abzweige und die Trennung aller FTDI-Ausgänge messen.
3. Leitungen befestigen, kurze Abgriffe und Zugentlastung herstellen.
4. Zunächst an einem RS232-Prüfstand mit bekannten Einstellungen und Daten testen.
5. Bei USB-Neustart, Portöffnen, Abziehen und ausgeschaltetem Pi den Einfluss auf
   die beobachtete Verbindung prüfen.
6. Signalpegel und Fehlerfreiheit mit angeschlossenem Messabgriff nachweisen.
7. Erst danach im freigegebenen Servicezustand an eine reale Anlage anschließen.

Das Einfügen eines Zwischenadapters unterbricht die bestehende Verbindung kurz.
Der Umbau wird deshalb nicht beiläufig im laufenden Anlagenbetrieb vorgenommen.
Die Empfangssoftware verwendet Rohmodus ohne Echo und ohne Hardware- oder
XON/XOFF-Flusssteuerung; vorhandene Steuerzeichen dürfen nicht herausgefiltert
werden. Auch dies ist vor einer vollständigen Rohdatenaufnahme zu testen.

## 6. Grenze der einfachen Parallelschaltung

Schraubklemmen machen die Verdrahtung lötfrei, aber nicht hochohmig oder galvanisch
getrennt. Ein zusätzlich angeschlossener FTDI-RS232-Empfänger belastet die Leitung.
RS232 ist als Punkt-zu-Punkt-Verbindung ausgelegt; übliche Empfängereingänge liegen
im kΩ-Bereich. Zwei parallel angeschlossene Empfänger können die zulässige Last
des vorhandenen Senders unterschreiten.
[TI zur RS232-Empfängerlast](https://www.ti.com/lit/an/snla037b/snla037b.pdf)

Der einfache Aufbau ist deshalb ein zu prüfender Laborabgriff. Für einen
zuverlässigen Feldeinsatz ist ein spezifizierter hochohmiger bzw. gepufferter und
bei Bedarf galvanisch getrennter RS232-TAP vorzuziehen. Ein gewöhnlicher
RS232-Isolator allein beweist noch keine ausreichend geringe zusätzliche Last.
Eine konkrete Feldlösung wird anhand der beiden Geräte, Kabellänge, Datenrate,
Potentialverhältnisse und verfügbaren Messwerte ausgewählt.
