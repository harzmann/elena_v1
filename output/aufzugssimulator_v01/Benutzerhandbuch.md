# Aufzugssimulator RP2040

Benutzerhandbuch V1.2 | 12. Dezember 2026 | Tiny-DLTNG-Testhardware


Ein autonomer Laboraufzug mit EG und vier Obergeschossen. Nach STARTEN im Tastermenü erzeugt die Firmware fortlaufend Rufe, fährt die Haltestellen an, betätigt Türen und speichert Zustände auf der SD. Der PC ist für den Dauerbetrieb nicht erforderlich.


![Testaufbau.png](Testaufbau.png)

| Lieferung | Datei / Verwendung |
| --- | --- |
| Firmware | aufzug_sim_rp2040.uf2 - per BOOTSEL auf Pico H kopieren |
| Aufbau | Testaufbau.pdf / .svg / .png - bildhafter Funktionsplan |
| Anzeige | Displayuebersicht.png + display/ - Firmware-Bildpuffer |
| Dokumentation | Benutzerhandbuch.pdf / .html / .md; I2C-Protokoll im Handbuch |
| Nachweise | Testbericht.json, Buildnachweis.json und Beispiellog.csv |
| Quellen | Quellcode/ - Firmware, Hosttests, Empfängerbeispiel und Werkzeuge |

Entwicklungsstand: Firmware gebaut und auf dem PC geprüft. Der reale Aufbau mit RP2040, OLED, RTC, SD und I2C-Gegenstelle ist noch abzunehmen. Ein Laborzustand wie NETZAUSFALL ist ein simuliertes Signal; die USB-Versorgung bleibt dabei eingeschaltet.



---


# Hardware vorbereiten

| Menge | Bauteil | Hinweis |
| --- | --- | --- |
| 1 | Raspberry Pi Pico H, RP2040, 2 MB | Vorhandenes Tiny-Board, D1 bleibt bestückt. Kein Pico 2. |
| 1 | Waveshare Pico-To-HAT | Vorhandener Adapter / Breakout. |
| 1 | Waveshare Pico-OLED-1.3 | SH1107, SPI-Werkseinstellung, zwei Taster. |
| 1 | DS3231-Modul mit Batterie | 0x68, 3,3 V, vorhandene Tiny-RTC. |
| 1 | microSD-SPI-Modul | Nur die bestätigte 5-V-Modulvariante mit Regler/Puffer an VBUS. |
| 1 | microSDHC, 8-32 GB | FAT32, keine automatische Formatierung. |
| 1 | USB-Datenkabel / Powerbank | Micro-USB direkt am Pico. |
| nach Bedarf | Jumper, 100 nF + 10-47 µF | Kurze Leitungen, am SD-Modul entkoppeln. |
| später | 2 x 4,7 kOhm | I2C0-Pull-ups nach 3,3 V; bereits vorhandene berücksichtigen. |

## Versorgung

Pico-Micro-USB versorgt die Baugruppe. Am Pico-To-HAT keinen zusätzlichen USB-Stromeingang anschließen. Zwischen PC und Powerbank umstecken. An GPIO und 3V3 niemals 5 V anlegen. OLED und RTC aus 3V3 versorgen; nur das bekannte 5-V-SD-Modul erhält VBUS.


Vor dem Einsetzen der SD den Modul-Reglerausgang prüfen: etwa 3,3 V. MISO und alle I2C-Leitungen dürfen am Pico höchstens 3,3-V-Logik führen. Bei einem anderen SD-Modul dessen Versorgung gesondert klären.


Bei RTC-Modulen mit Ladeschaltung darf eine CR2032 nicht geladen werden. Die bereits im Tiny-Aufbau geprüfte Batterie-/Ladebeschaltung übernehmen. Ohne gültige RTC läuft die Simulation weiter; UTC wird als unbekannt markiert.


## Abgrenzung zum Tiny-Downloader

Die neue UF2 ist eigenständig und ersetzt das derzeitige Tiny-Programm auf dem verwendeten Pico. Tiny-SD-Daten vorher sichern; am besten eine eigene Simulator-SD benutzen. Die Firmware bietet USB-CDC, keinen USB-Datenträger. MAX3232 und Smartcard-/RFID-Module werden nicht benötigt und für diesen Test abgesteckt.



---


# Verdrahtung: drei Pinarten

GP ist die GPIO-Nummer. Pico-Pin meint den physischen Pin am Pico. HAT-Pin meint den physischen Kontakt der linken 40-poligen Leiste des Pico-To-HAT. Diese Zahlen sind nicht austauschbar. Spannungsfrei verbinden und Durchgang prüfen.


| Verbindung | Pico-Netz | Pico | HAT | Bedeutung |
| --- | --- | --- | --- | --- |
| SD VCC | VBUS | 40 | 2 (oder 4) | Nur bestätigtes 5-V-Modul |
| SD GND | GND | 38 | 6 | Gemeinsame Masse |
| SD CS | GP13 | 17 | 33 | Nicht GP17: dort liegt KEY1 |
| SD MISO / DO | GP16 | 21 | 36 | SPI0 RX |
| SD SCK / CLK | GP18 | 24 | 12 | SPI0, Betrieb 1 MHz |
| SD MOSI / DI | GP19 | 25 | 35 | SPI0 TX |
| RTC VCC | 3V3 OUT | 36 | 1 (oder 17) | 3,3 V |
| RTC GND | GND | 38 | 6 | Gemeinsame Masse |
| RTC SDA | GP6 | 9 | 31 | I2C1, 100 kHz |
| RTC SCL | GP7 | 10 | 26 | I2C1, 0x68 |
| OLED DC / CS | GP8 / GP9 | 11 / 12 | 24 / 32 | Gestecktes Modul |
| OLED SCK / MOSI | GP10 / GP11 | 14 / 15 | 23 / 19 | SPI1, 2 MHz |
| OLED RESET | GP12 | 16 | 21 | Gestecktes Modul |
| KEY0 / KEY1 | GP15 / GP17 | 20 / 22 | 29 / 11 | Aktiv LOW, interne Pull-ups |
| Später I2C SDA | GP4 | 6 | 8 | Simulator ist Slave 0x42 |
| Später I2C SCL | GP5 | 7 | 10 | Gegenstelle ist Master |
| Später I2C GND | GND | 38 | 6 | Nur Masse gemeinsam |

OLED-Versorgung über die gesteckte Leiste: Pico36 = 3V3, Pico38 = GND. Die OLED-Kontakte müssen nicht zusätzlich verdrahtet werden. Die Tabelle nennt HAT-Abgriffe auch für interne OLED-Netze nur zur Zuordnung.


I2C0 später möglichst unter 30 cm, gemeinsame Masse und Pull-ups ausschließlich nach 3,3 V. Nicht zwei Reglerausgänge verbinden. Ein bereits belegter RTC-Bus des Notrufsystems ist für diese Verbindung nicht automatisch geeignet; Master-Pins und Adresskonflikte im Zielprojekt prüfen.



---


# In zehn Minuten in Betrieb

1. Aktuelle Tiny-UF2 und benötigte SD-Daten sichern. Den Simulator auf einem separaten Test-Pico oder mit rückspielbarer Tiny-Firmware betreiben.


2. Module spannungsfrei nach dem Plan verbinden. 5V/3V3, SD-CS und die verschiedenen Pinarten gegenprüfen. Die SD am PC als FAT32 vorbereiten; die Firmware formatiert keine Karte.


3. BOOTSEL am Pico gedrückt halten, Pico-Micro-USB mit dem PC verbinden und BOOTSEL loslassen. Auf RPI-RP2 ausschließlich aufzug_sim_rp2040.uf2 kopieren.


4. Nach dem Neustart erscheint das Menü mit STOPP und STARTEN. KEY1 kurz drücken und loslassen: Die Simulation startet. Die Initialphase dauert zwei Sekunden. Der erste Zufallsruf folgt frühestens nach acht aktiven Sekunden; weitere Rufintervalle liegen zwischen 8 und 25 Sekunden.


5. KEY0 öffnet das Menü. ANZEIGE mit KEY0 anwählen und KEY1 bestätigen: Die Statusseiten wechseln zyklisch Fahrt -> Rufe -> Diagnose. Bis zur Diagnose wiederholen; dort RTC OK und SD AKTIV prüfen. Die Anzeige verwendet jetzt das Hochformat 64 x 128; UTC muss oben links stehen.


6. Bei unbekannter UTC die Uhr über USB stellen. Im Python-Werkzeug zuerst den COM-Port auflisten, dann die PC-UTC übernehmen. Andere Programme schließen, die denselben COM-Port öffnen.


7. Über Menü ANZEIGE zur Fahransicht zurückschalten. Mindestens eine Auf- und eine Abfahrt beobachten. Auf der SD erscheinen L0000001.CSV, L0000002.CSV usw.; jede Sitzung erhält eine neue Datei.


8. Für autonomen Betrieb die PC-Verbindung gegen eine Powerbank mit dauerhaftem Ausgang tauschen. Der PC stellt ausschließlich über USB die Zeit; im Dauerbetrieb liefert die DS3231 die Uhr.


9. Zum Auslesen KEY1 mindestens 1,5 Sekunden halten, loslassen und auf SD FREI warten. Erst dann Versorgung trennen und Karte im PC lesen.


10. Die physische Abnahme am Ende des Handbuchs durchführen, bevor der Simulator mit einer I2C-Gegenstelle verbunden wird.


```text
python -m pip install pyserial
python Quellcode/tools/console.py --list
python Quellcode/tools/console.py --port COM8 --set-time
python Quellcode/tools/console.py --port COM8 --command STATUS
```

COM8 ist ein Beispiel. USB-CDC arbeitet mit Zeilenbefehlen; ein Terminal mit 115200 Baud, 8N1 und CR/LF ist ebenfalls nutzbar. Es gibt keine automatische Zeitübernahme durch bloßes Einstecken.



---


# Starten und beenden

![Menue_Start_Stop.png](Menue_Start_Stop.png)

Nach dem Einschalten bleibt die Simulation gestoppt. KEY0 bewegt den Auswahlpfeil, KEY1 bestätigt beim Loslassen. STARTEN beginnt einen neuen Lauf in der gewählten Betriebsart. Das Menü schließt und die Fahransicht erscheint.


Während des Laufs öffnet KEY0 das Menü wieder. Der erste Eintrag lautet jetzt BEENDEN. KEY1 beendet den Lauf, setzt den virtuellen Fahrkorb ins EG zurück und zeigt wieder STARTEN. Simulationszeit, Rufliste, Last, Fehler und Fahrtenzähler werden dabei zurückgesetzt; die Ereignissequenz bleibt fortlaufend.


PAUSE hält dagegen den aktuellen Ablauf zum Fortsetzen fest. Ein geöffnetes Menü pausiert den laufenden Aufzug nicht automatisch. MODUS wechselt NORMAL / DEMO / MANUELL. ANZEIGE schaltet zur nächsten der drei Statusseiten; ZURUECK kehrt zur aktuellen Seite zurück.


BEENDEN lässt RTC, USB, I2C und SD-Diagnose aktiv. Das Log enthält den Stopp und weitere Statusmeldungen. Vor Entnahme der Karte zusätzlich SD FREI im Menü wählen und die sichtbare Freigabe abwarten. USB bietet dieselben Laufaktionen mit START und STOP.



---


# Bedienung und Display

| Bedienung | Aktion beim Loslassen |
| --- | --- |
| KEY0 kurz | Statusseite: Menü öffnen; im Menü: nächste Auswahl |
| KEY1 kurz | Im Menü bestätigen; auf Statusseiten Pause / Weiter bei aktivem Lauf |
| KEY0 mindestens 1,5 s | Menü öffnen bzw. ohne Aktion zur Statusseite zurück |
| KEY1 mindestens 1,5 s | SD-Logging beenden und Karte sicher freigeben |

Taster werden 30 ms entprellt. Ein beim Einschalten gehaltener Taster löst beim ersten Loslassen keine Aktion aus. Eine lange Aktion ersetzt die kurze Aktion. Nach SD-Freigabe ist ein Neustart erforderlich, um erneut zu loggen.


| Betriebsart | Verhalten |
| --- | --- |
| NORMAL | Fortlaufende Zufallsrufe, keine automatischen Störungen. Standard nach jedem Neustart. |
| DEMO | Zusätzlich neun Störungen in fester Reihenfolge. Frühestens alle 90 Simulationssekunden; Tür-/Wartungsfälle warten eine Haltestelle ab. Automatisches Rücksetzen nach mindestens 15 s, sobald der Fahrkorb steht. |
| MANUELL | Keine neu erzeugten Zufallsrufe. Ziele über CALL 0..4 vorgeben. Ein laufender Auftrag wird durch den Moduswechsel nicht abgebrochen. |

## Die drei Seiten

Fahrt im Hochformat 64 x 128: Links stehen UTC (Stunden:Minuten, darunter SS für Sekunden), Zustand, aktuelle Etage, Richtungspfeil und Ziel. Lange Zustandsnamen werden auf zwei Zeilen verteilt oder abgekürzt. -- bedeutet zwischen Haltestellen. V MM/S zeigt die Geschwindigkeit mit Vorzeichen; T die Türöffnung und L die Last in Prozent. EG = 0; Obergeschosse = 1 bis 4. P neben UTC bedeutet Pause.


Rufe/Betrieb: Modus, offene Rufe als fünfstellige Maske, abgeschlossene Fahrten, Fehlernummer und Signalflags. Diagnose: RTC, SD, verlorene Logdatensätze und Timingwarnung. Die Pico-LED blinkt als Lebenszeichen mit 1 Hz; Diagnose erfolgt am Display.


PAUSE hält Position, Tür und Simulationszeiten an. RTC, USB, I2C und das sekundliche Log laufen weiter. Pause wird im I2C-Status mitgeliefert.



---


# Schacht, Türen und Last

![Hochformat_Tuer_Last.png](Hochformat_Tuer_Last.png)

Alle Seiten lassen umlaufend genau einen Pixel schwarz. Die nutzbare Fläche ist 62 x 126 Pixel. Die Anzeige ist gegenüber V1.0 um 90 Grad gedreht und nutzt das natürliche Hochformat des OLEDs. Die Firmware rotiert den Bildpuffer für die vorhandene SH1107-SPI-Ansteuerung. Verdrahtung und SPI-Werkseinstellung bleiben wie im Tiny-Aufbau. Baugruppe so halten, dass UTC oben links lesbar ist.


| Element | Bedeutung |
| --- | --- |
| Schacht rechts | Durchgehend innerhalb des umlaufenden schwarzen 1-Pixel-Rands; fünf Etagenmarkierungen 0 bis 4. |
| Fahrkorb | Bewegt sich entsprechend der simulierten Position. EG unten, 4. OG oben. |
| Oberer Balken im Korb | Zwei Türflügel: geschlossen = ausgefüllter Balken, beim Öffnen wächst ein schwarzer Spalt in der Mitte; offen = freier Innenraum. |
| Unterer Balken im Korb | Füllstand der Last: leer bei 0 %, vollständig gefüllt bei 100 %. Die Türdarstellung beeinflusst den Lastbalken nicht. |
| Ausrufezeichen am Korb | Last über 100 %; der Balken bleibt voll. L zeigt weiterhin den tatsächlichen Wert, z. B. 115 %. |
| T / L links unten | Exakte Prozentwerte ergänzen die auf wenige Pixel gerundete grafische Darstellung. |

Die Grafik wird wie die übrige Fahransicht mit 5 Hz aus den Simulationswerten aktualisiert. Displayablauf_Hochformat.gif zeigt eine echte Modellfahrt samt Türablauf in derselben Geschwindigkeit. Die fünf Vergleichsbilder oben sind gezielte Darstellungsfälle des Renderers.



---


# Fahrprofil und Zustände

Haltestellen bei 0 / 3 / 6 / 9 / 12 m. Normalfahrt: maximal 1,0 m/s und 0,65 m/s². Nach der Bremsrampe folgen 50 mm Einfahrt mit 0,08 m/s. Türbewegung: jeweils zwei Sekunden; Offenhaltezeit: 4,5 s; Verriegelungsprüfung: 0,6 s. Eine EG-4-Fahrt dauert ab Start ohne offene Tür etwa 16 Sekunden bis zur Ankunft; mit Türbewegungen entsprechend länger.


| ID | Zustand | Verhalten |
| --- | --- | --- |
| 0 | START | Zwei Sekunden Initialphase; Position EG angenommen. |
| 1 | BEREIT | Warten auf Rufe; nächstes Ziel nach kürzester Entfernung. |
| 2 | TUER ZU | Tür schließt; bis vollständig geschlossen keine Fahrt. |
| 3 | VERRIEGELN | Geschlossene Tür wird vor der Fahrt verriegelt. |
| 4 | ANFAHREN | Beschleunigung bis zur Reisegeschwindigkeit. |
| 5 | FAHRT | Konstante Reisegeschwindigkeit. |
| 6 | BREMSEN | Verzögerung auf die Einfahrposition. |
| 7 | BUENDIG | Langsame Einfahrt und exaktes Erreichen der Etage. |
| 8 | TUER AUF | Tür entriegelt und öffnet am Halt. |
| 9 | OFFEN | Fahrgastwechsel; Last wird auf 15-85 % gesetzt. |
| 10 | LICHTSCHRANKE | Lichtschranke: Tür wieder öffnen und offen halten. |
| 11 | UEBERLAST | 115 % Last; Tür offen halten und Fahrt sperren. |
| 12 | NOTHALT | Simulierte Bremsung und aktiviertes Notrufsignal. |
| 13 | NETZAUSFALL | Netzsignal aus; Bremsung, danach Stillstand. |
| 14 | BEFREIUNG | Langsame Rückführung zur nächsten Etage mit 0,15 m/s. |
| 15 | BRANDFAHRT | Brandrückruf EG; dort Türen dauerhaft offen. |
| 16 | INSPEKTION | Prüfbetrieb; CALL fährt langsam mit 0,3 m/s. |
| 17 | WARTUNG | Außer Betrieb; kein automatischer Fahrtauftrag. |
| 18 | TUERFEHLER | Türverriegelungsfehler; Fahrt gesperrt. |
| 19 | SICHERHEIT | Sicherheitskette geöffnet; Bremsung, dann Halt. |

Modellgrenzen: Ein einzelner Fahrkorb, keine Gruppensteuerung; Rufe sind Zielhaltestellen ohne getrennte Auf/Ab-Richtung. Es gibt keine gemessenen Sensoren, keine Lastberechnung aus Personen und kein ruckbegrenztes Antriebsmodell. Sicherheitsbremsung verwendet 1,6 m/s²; die Befreiungsfahrt ist ein vereinfachtes Laborverfahren.



---


# Störungen gezielt prüfen

| FAULT | Szenario | Verhalten |
| --- | --- | --- |
| 0 | Rücksetzen | Nur im Stillstand; zwischen Etagen folgt eine Befreiungsfahrt. |
| 1 | Lichtschranke | Nur an Haltestelle ohne Bewegung; Tür öffnet und bleibt offen. |
| 2 | Überlast | Nur am Halt; Last 115 %, keine Fahrtfreigabe. |
| 3 | Nothalt | Bremsung + Notrufsignal. |
| 4 | Netzausfall | Netzsignal aus, bremsen und halten. USB bleibt versorgt. |
| 5 | Brand | Aktuelle Fahrt bis zur Zielhaltestelle, dann EG; dort offen halten. |
| 6 | Inspektion | Nur am Halt aktivieren; CALL 0..4 fährt mit 0,3 m/s. |
| 7 | Wartung | Nur am Halt aktivieren; Rufe werden nicht abgearbeitet. |
| 8 | Türfehler | Nur am Halt; Verriegelung gestört, Fahrt gesperrt. |
| 9 | Sicherheitskette | Sicherheitssignal aus, bremsen und halten. |

USB-ausgelöste Störungen bleiben bis FAULT 0 aktiv. Türstörungen werden während der Fahrt ausdrücklich abgewiesen. Das Demoprofil setzt seine Störungen nach dem Warteintervall selbst zurück. Ein aktiver Fehler muss zunächst mit FAULT 0 zurückgesetzt werden, bevor ein anderer Fehler angenommen wird. Mehrere gleichzeitige Fehlerprofile werden nicht modelliert.


## Reproduzierbare Versuche

```text
START
MODE MANUAL
CALL 4
# Während FAHRT:
FAULT 4
# Auf Stillstand warten, dann:
FAULT 0
# Befreiungsfahrt zur nächsten Etage beobachten.
```

```text
START
MODE MANUAL
# An einer Haltestelle und im Stillstand:
FAULT 6
CALL 1
# Langsamfahrt abwarten, dann FAULT 0.
ALARM 1
ALARM 0
```

Kommentarzeilen beginnend mit # sind Erläuterungen und werden nicht an das Gerät gesendet. ALARM 1/0 setzt das eigenständige Notrufsignal ohne Bewegungsänderung. FAULT 3 verbindet Nothalt und Alarm. FAULT 0 löscht auch das Notrufsignal.



---


# USB-Befehle und Uhrzeit

| Befehl | Wirkung |
| --- | --- |
| START / STOP | Neuen Lauf starten / beenden und ins EG zurücksetzen. |
| HELP | Befehlsliste ausgeben. |
| STATUS | Zustand, Position, Etage, Ziel, Fehler, RTC, SD und Verluste. sd=2 aktiv, sd=32 freigegeben, sd=0 nicht bereit. |
| CALL 0 ... CALL 4 | Haltestelle anfordern; mehrere Ziele bleiben in einer Rufmaske. |
| MODE NORMAL / DEMO / MANUAL | Betriebsart wechseln. MANUAL löscht die Rufmaske; das aktuelle Fahrziel bleibt. |
| FAULT 0 ... FAULT 9 | Fehlerprofil wie auf der vorherigen Seite. |
| ALARM 0 / ALARM 1 | Notrufsignal unabhängig vom Fahrprofil setzen. |
| PAUSE / RUN | Aktiven Lauf pausieren / fortsetzen; RUN startet auch aus STOPP. |
| TIME <epoch> | DS3231 mit UTC-Unixsekunden setzen; 2000-2099. |
| SDSTOP | Logpuffer leeren, Datei synchronisieren und schließen. Danach OLED prüfen. |

## UTC ohne Sommerzeitfehler

RTC und Logs verwenden UTC. Das OLED zeigt ausdrücklich UTC; im Winter liegt Berlin eine Stunde, im Sommer zwei Stunden voraus. Eine Zeitzoneneinstellung ist in dieser Version nicht enthalten. TIME schreibt die Uhr, prüft die Rücklesung und löscht erst dann das Oscillator-Stop-Flag.


Eine gültige DS3231 wird beim Start und alle zehn Sekunden gelesen. Zwischen den Abfragen wird die Zeit monoton fortgeschrieben. Fehlt die Uhr oder ist ihr Kalender / OSF ungültig, sind utc_epoch und I2C-Zeit 0; die Displayanzeige lautet UTC FEHLT in der Fahransicht bzw. UNBEKANNT in den Statusseiten. Die Fahrabläufe hängen ausschließlich an der monotonen Simulationszeit.


Eine nachträgliche Zeitkorrektur kann UTC springen lassen. Deshalb enthält jeder Logeintrag zusätzlich uptime_ms und sim_ms. Ohne gültige RTC verwendet nur der FAT-Dateizeitstempel ersatzweise 01.01.2000; dieser ist dann keine verlässliche Ereigniszeit.


## Schnittstellengrenzen

USB-Befehle gelten im RAM, nicht als dauerhafte Konfiguration. Nach Neustart wartet das Menü im Modus NORMAL im EG auf STARTEN. Geschwindigkeit, Geschosshöhe und Wartezeiten sind Firmwarekonstanten in src/sim.h. Die DS3231 behält die gestellte Zeit bei funktionierender Pufferbatterie.



---


# SD-Log und Diagnose

Core 0 berechnet alle 20 ms den Fahrkorb und aktualisiert das OLED mit 5 Hz. Core 1 schreibt ausschließlich auf die SD. Ein Puffer nimmt 256 Logdatensätze auf. Zustands-/Ruf-/Modusänderungen sowie Diagnoseänderungen werden zusätzlich zum sekundlichen Status protokolliert. Der USB-PC erhält keinen gleichzeitigen Dateizugriff.


Die Dateien heißen L0000001.CSV aufwärts; vorhandene Dateien werden nicht überschrieben. Bei 16 MiB wird eine neue Datei begonnen. Die Firmware synchronisiert ungefähr jede Sekunde und bei SDSTOP. Es werden keine alten Logs gelöscht. Bei voller/fehlender/defekter SD läuft die Simulation weiter und SD FEHLER erscheint. Wiederaufnahme nach Fehler oder SDSTOP erfordert Neustart.


| Felder | Inhalt |
| --- | --- |
| uptime_ms / sim_ms | Zeit seit Start bzw. aktive Simulationszeit, jeweils 64 Bit. |
| utc_epoch / seq | UTC-Unixsekunden (0=unbekannt); Ereignissequenz 32 Bit. |
| state / floor / target | Zustandsname, aktuelle Etage (-1=zwischen), Ziel 0..4. |
| position_mm / speed_mm_s | Schachtposition 0..12000; Geschwindigkeit mit Vorzeichen. |
| door_pct / load_pct | Öffnung 0..100 %; Last der Nennlast, bei Überlast 115. |
| calls / flags / fault / mode | Rufbitmaske, Signalflags als Dezimalzahl, Fehler 0..9, Modus 0..2. |
| trips / health | Abgeschlossene Fahrten und Diagnosebitmaske. |
| log_dropped / timing_overruns | Verworfene Datensätze / verworfene Echtzeit-Nachholphasen. |

Beispiellog.csv ist ein 40-Minuten-Hostlauf desselben C++-Kerns mit simulierten UTC-Zeitstempeln. Es belegt das Datenformat, nicht reale SD-Schreibzugriffe. Der Logverlustzähler erfasst nicht speicherbare Datensätze und Pufferüberläufe. Bei einem f_sync-Fehler kann die genaue Anzahl verlorener, schon gepufferter SD-Datensätze nicht bestimmt werden.


## Fehlerbehebung

OLED dunkel: Versorgung, SPI-Werkseinstellung und GP8-12 prüfen; die SPI-Schnittstelle bestätigt keinen angeschlossenen Bildschirm. SD nicht bereit: FAT32, 5-V-Modulrevision, GP13-CS, MISO-Pegel und kurze Leitungen prüfen. RTC unbekannt: GP6/7, 0x68, Pull-ups, Batterie/OSF und TIME prüfen. ZEITFEHLER: mindestens einmal blieb die Hauptschleife mehr als fünf 20-ms-Schritte zurück; die Simulation meldet dies, holt aber die verlorene Zeit nicht unbegrenzt nach.


Ein Stromausfall kann trotz f_sync den letzten Eintrag oder FAT-Strukturen beschädigen. Zum Entnehmen immer SDSTOP nutzen und die sichtbare Freigabe abwarten. Die Simulation nach SDSTOP läuft weiter, erzeugt jedoch bewusst keine weiteren SD-Datensätze.



---


# I2C-Protokoll V1: 32 Byte

Simulator: Slave 0x42 (7-Bit), I2C0 auf GP4/GP5. Der spätere Notruf-Datenlogger ist Master. Zuerst ein Registerbyte 0 schreiben, dann 32 Byte lesen; Repeated START ist unterstützt. Ein Snapshot wird zu Beginn der Lesephase eingefroren. Registerzeiger läuft modulo 32 weiter. Zusätzliche Schreibbytes werden ignoriert. Keine Steuerbefehle über I2C.


| Offset | Typ | Bedeutung |
| --- | --- | --- |
| 0 | u8 | 0xA5 - Kennung |
| 1 / 2 | u8 / u8 | Version 1 / Länge 32 |
| 3 | u8 | Zustand 0..19, Reihenfolge wie Zustandstabelle |
| 4..5 | u16 | Ereignissequenz, untere 16 Bit |
| 6..9 | u32 | Reale Betriebssekunden; laufen auch in PAUSE weiter |
| 10..13 | u32 | UTC-Unixsekunden; 0 wenn ungültig |
| 14 | i8 | Etage 0..4; -1 (0xFF) zwischen Haltestellen |
| 15 / 16 | u8 / i8 | Ziel 0..4 / Richtung -1, 0, +1 |
| 17 / 18 | u8 / u8 | Türöffnung % / Last % der Nennlast |
| 19 | u8 | Fehler 0..9, wie FAULT-Tabelle |
| 20..21 | u16 | Position in mm, 0..12000 |
| 22..23 | i16 | Geschwindigkeit in mm/s, vorzeichenbehaftet |
| 24..25 | u16 | Signalflags, siehe Folgeseite |
| 26 | u8 | Rufe: Bit0=EG ... Bit4=4. OG |
| 27 | u8 | Modus: 0=NORMAL, 1=DEMO, 2=MANUELL |
| 28..29 | u16 | Fahrten, untere 16 Bit |
| 30 | u8 | Diagnosebits, siehe Folgeseite |
| 31 | u8 | CRC-8 über Bytes 0..30 |

Mehrbytewerte: Little Endian. Vorzeichenwerte: Zweierkomplement. CRC-8/SMBUS: Polynom 0x07, Initialwert 0, kein Reflektieren, XOR-Ausgang 0. Prüfvektor ASCII 123456789 ergibt 0xF4. I2C-Sequenz und Fahrten laufen nach 65535 auf 0 über; sie sind keine unbegrenzten Zähler.


I2C liefert aktuelle Zustände, keine bestätigte Ereigniswarteschlange. Kurze Zustände oder Alarmimpulse können zwischen Abfragen verloren gehen. Für spätere garantiert vollständige Ereignisübernahme ist zusätzlich ein quittiertes Ereignisprotokoll erforderlich. Das lokale SD-Log bleibt die ausführlichere Spur.



---


# I2C-Signale und Einbindung

| Signalbit | Bedeutung bei 1 |
| --- | --- |
| 0 | Tür vollständig offen (mindestens 99 %) |
| 1 | Tür verriegelt |
| 2 | Fahrkorb in Bewegung |
| 3 / 4 | Aufwärts / abwärts |
| 5 / 6 | Sicherheitskette geschlossen / Netz vorhanden |
| 7 / 8 | Notrufsignal aktiv / Überlast |
| 9 / 10 / 11 | Inspektion / Brand / Wartung |
| 12 / 13 | Einfahrt / Türzone (innerhalb 15 mm einer Etage) |
| 14 / 15 | Reserviert, 0 |

| Diagnosebit (Byte 30) | Bedeutung bei 1 |
| --- | --- |
| 0 | RTC gültig |
| 1 | SD-Logging aktiv |
| 2 | Simulation pausiert |
| 3 | Mindestens ein Logdatensatz nicht speicherbar |
| 4 | Mindestens eine Timingüberschreitung |
| 5 | SD geschlossen und zur Entnahme freigegeben |
| 6 | Simulation beendet / wartet auf STARTEN |
| 7 | Reserviert, 0 |

Bei beendeter Simulation ist Byte 30 Bit 6 gesetzt. Zustand 0 (START) bezeichnet dann die wartende Grundstellung; beim nächsten STARTEN läuft die Initialphase. Start/Stopp erzeugt einen Sequenzwechsel, setzt jedoch nicht die reale Betriebszeit zurück. Empfänger sollen diese Flanken als Laufgrenzen protokollieren.


## Empfängerablauf

10 Hz abfragen. Erst Kennung, Version, Länge und CRC prüfen, dann Felder übernehmen. Bei Lesefehler/CRC-Fehler den alten Datensatz als veraltet markieren. Nach drei Sekunden ohne fortschreitende Betriebssekunden oder gültige Antwort Kommunikationsausfall loggen. Nach Wiederverbindung einen neuen Datensatz protokollieren; rückläufige Betriebszeit bedeutet wahrscheinlich Simulatorneustart.


Das Beispiel docs/i2c_receiver_example.cpp zeigt timeoutbegrenztes Lesen im Pico SDK. Es ist eine Vorlage für die spätere Gegenstelle und wird nicht auf dem Simulator ausgeführt. Die vorhandene Notruf-Firmware wurde für diese Lieferung nicht verändert. Laborbus und Ereigniszuordnung müssen dort noch integriert werden.


```text
Master -> 0x42: WRITE [0x00]
Repeated START
Master <- 0x42: READ 32 Byte
STOP

velocity = int16_le(bytes[22:24])
floor = -1, wenn bytes[14] == 0xFF
notruf = (uint16_le(bytes[24:26]) & 0x0080) != 0
```


---


# Prüfnachweise und Abnahme

| Prüfung | Ergebnis |
| --- | --- |
| Firmwarebuild | RP2040 / Pico SDK 2.2.0; 179476 Byte BIN, 702 UF2-Blöcke. |
| Dauerlauf | 24 Stunden simulierte Normalzeit; mehr als 2000 Fahrten. |
| Szenarien | 40 Minuten Demo: alle 20 Zustände und neun Fehlerprofile erreicht. |
| Invarianten | Position im Schacht; Geschwindigkeit begrenzt; Bewegung nur bei geschlossener, verriegelter Tür. |
| Zusatzprüfungen | Pause, Inspektion, Notrufsignal, Rettungsfahrt, Brandrückruf und Ablehnen unzulässiger Türfehler. |
| RTC-Treiber | Mock-I2C: Kalender 2000-2099, Schaltjahre, 12/24 h, BCD, OSF, fehlende Uhr und Rücklesung. |
| Datenformat | Unabhängige Python-Prüfung von CRC/Endian/Vorzeichen und CSV. |
| Bildnachweis | Der tatsächliche C++-Renderer erzeugt die 64x128-Pixeldateien. |
| Physische Prüfung | Noch offen: kein angeschlossener Pico und keine echten Peripheriezugriffe. |

Die langen Simulationsläufe werden auf dem PC beschleunigt ausgeführt. Sie prüfen die Zustandsmaschine, nicht einen 24-stündigen Echtzeitbetrieb auf dem Mikrocontroller. Gemessene SD-Latenzen, Interruptzeiten und elektrische I2C-Pegel liegen noch nicht vor.


## Am realen Prüfplatz abhaken

[ ] Versorgung, GPIO-/HAT-Zuordnung und Kurzschlussfreiheit messen.


[ ] Alle drei OLED-Seiten und beide Taster einschließlich Langdruck prüfen.


[ ] RTC stellen, Versorgung trennen, wieder starten und Backupzeit kontrollieren.


[ ] Mindestens 24 h mit echter SD loggen; keine Timing-/Verlustwarnungen.


[ ] Alle neun FAULT-Profile und Befreiungsfahrt nachvollziehen.


[ ] SDSTOP abwarten; CSV am PC lesen und Zeilen auf Vollständigkeit prüfen.


[ ] Fehlende / volle SD und ungültige RTC gezielt testen.


[ ] I2C mit Testmaster bei 100 kHz lesen: 32 Byte, CRC, Pause, Ausfall und Neustart.



---


# Quellen und Firmware nachbauen

Hardwarebasis: Z:/Entwicklung/dtco_download/dtco_download_pico/docs/TESTAUFBAU_PICO_H.md sowie TESTAUFBAU_DEBUG_RTC_USB.md und RTC_USB_SMARTCARD.md. Pinprofil: firmware/bench/bench_profile.py. Die Originaldateien und das Tiny-Projekt wurden nicht verändert.


Waveshare Pico-OLED-1.3: SH1107, SPI und Taster: https://www.waveshare.com/wiki/Pico-OLED-1.3


Pico-To-HAT: Hersteller-Pinabbildung: https://www.waveshare.com/img/devkit/accBoard/Pico-To-HAT/Pico-To-HAT-details-intro.jpg


Raspberry Pi Pico SDK: Hardware und Slave-I2C: https://www.raspberrypi.com/documentation/pico-sdk/hardware.html


DS3231-Datenblatt: https://www.analog.com/media/en/technical-documentation/data-sheets/DS3231.pdf


FatFs-SPI-Treiber: https://github.com/carlk3/no-OS-FatFS-SD-SPI-RPi-Pico


## Werkzeuge und reproduzierbare Quellen

Getestet unter Windows mit Python 3.11, CMake, Ninja und Arm GNU Toolchain 14.2. Die Lieferung enthält den FatFs-Treiber samt Lizenz. Pico SDK 2.2.0 und TinyUSB werden anhand der Lockdatei geholt. Buildpfade liegen in Ihrem Benutzerprofil, nicht im installierten Tiny-Projekt.


```text
python tools/setup.py
python tools/build.py
python -m pip install ziglang==0.13.0
python tools/test.py
```

Die Befehle im Ordner Quellcode ausführen. Für Dokumentneuerzeugung zusätzlich reportlab, pillow, pypdf und Poppler (pdftoppm) installieren, dann python tools/documents.py. Dieses Skript benötigt zuvor die Host-Bildpuffer und die Build-/Testberichte.


Buildnachweis.json enthält Quell- und Firmware-SHA256. dependencies.lock.json fixiert Pico SDK, TinyUSB und FatFs. Lizenztexte stehen in licenses/. Die SH1107-Transferfolge folgt der öffentlichen Herstellerreferenz; Simulationskern, Schriftglyphen, Bedienung und I2C-Datenformat sind eigene Projektimplementierungen.


Kein Einsatz als reale Aufzugssteuerung: Der Simulator erzeugt Testdaten und steuert weder Motor, Türantrieb noch eine reale Sicherheitskette. Elektrische Messung und physische Abnahme des Testaufbaus bleiben Voraussetzung für dessen Anschluss.
