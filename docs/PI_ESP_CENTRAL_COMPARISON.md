# Direkter Vergleich: ESP32- und Pi-Zentrale über WLAN

Copyright (c) 2026 Jörg Harzmann.

## Ziel und unveränderter Sprachweg

Geprüft wird, ob die bisherige Aufgabenteilung mit einer ESP32-Zentrale die erforderliche Sprachqualität und einen zuverlässigen Notruf-/Wiederanlauf erreicht oder ob der Austausch der Zentrale die nachgewiesenen Probleme beseitigt.

**Fahrkorb ESP32 → Büro-AP → jeweilige Zentrale → derselbe Internetzugang → Hetzner-Pilotzentrale.** Beide Zentralen übernehmen weiterhin lokale Fahrkorb-Verbindung, SIP/P100, Sprachverarbeitung und Pilot-Kommunikation. Eine direkte Pilot-Verbindung aus der Fahrkorbsprechstelle wird in diesem Vergleich nicht eingeführt. LAN dient nicht als heimlicher Ersatz für WLAN.

Ein positives Ergebnis belegt die getestete Ausführung unter den gemessenen Bedingungen. Es ist keine Serienfreigabe für SPE/4G. Ein negatives Ergebnis beider Zentralen beweist nicht, dass die Architektur grundsätzlich unmöglich ist; dann sind insbesondere Fahrkorb, gemeinsamer Netzwerk-/Serverpfad und der neue Pi-Port weiter zu trennen.

## Referenzen und Vergleichbarkeit

- Bisheriger ESP32-Betriebsstand: Zentrale **0.11.32**, Fahrkorb **0.11.22**. Der SRAM-Diagnosestand 0.11.34 ist getrennt zu kennzeichnen und nicht ungeprüft als identischer Leistungsstand zu behandeln.
- Pi: geprüftes Zentralenimage 82, Zentralendienst 0.1.0; Fahrkorb weiterhin unverändert.
- Aktuelle portable Pufferpolitik: 16 lokale Mikrofonplätze, neun Vorlaufframes und neun RTP-Vorlaufframes. Die übrigen tatsächlich wirksamen Puffer, Taktung und Medienfreigaben vor jedem Lauf dokumentieren.
- Dieselbe Pilot-Gerätekennung und IP werden nacheinander benutzt, niemals gleichzeitig. Beim Wechsel die andere Zentrale ausschalten.
- Gleiche Fahrkorbposition, Audio-/AEC-Einstellungen, WLAN-Band, Büro-AP/BSSID/Kanal soweit feststellbar, Internetzugang, Gegenstelle und Referenz-Audiosequenzen. Lautstärke und Mikrofonposition bleiben erhalten.
- Gleiche Gesprächsdauer, gleiche Messfenster, gleiches Diagnose-Abfrageintervall und vergleichbare Weblast. Rufaufbau und Nutzsprache getrennt auswerten.
- In der zuletzt gelesenen ESP32-Konfiguration sind der einzelne Aufzugssimulator und sein Autostart aktiviert. Das wird beim historischen Vergleich ausgewiesen; für den Vergleich der Sprachverarbeitung werden die Simulatoren auf beiden Plattformen deaktiviert. Konfigurationsänderungen erfolgen erst im kontrollierten Leerlauf und werden protokolliert.

Zwei Vergleiche sind getrennt zu führen:

| Vergleich | Zweck | Grenze |
|---|---|---|
| Bisheriger ESP32-Stand gegen Pi | Anschluss an vorhandene Messungen mit den damaligen Profilen | Display- und AP-Unterschiede ausdrücklich ausweisen |
| Beide möglichst ohne Display und Service-AP, Web-UI bei gleicher Last | Bewertung der Zentrale im vorgesehenen Betrieb ohne Display | Ein entsprechender ESP32-Teststand ohne zusätzliche SRAM-Eigentümerinstrumentierung muss vorab bereitstehen beziehungsweise sein Zusatzverbrauch offen ausgewiesen werden |

Service-AP danach als eigene Lastvariante zuschalten. Der ESP32 verwendet dabei ein Funkgerät für AP/STA, der Pi den separaten RT3070. Dieses Ergebnis bewertet die jeweilige Gesamtausführung und darf nicht allein der CPU oder SRAM-Größe zugeschrieben werden.

## Ablauf nach dem realen Pi-Start

1. Identitäten, Versionen, WLAN-Routen, Uhrzeit, Fahrkorb-AEC und Pilot-Anmeldung prüfen. Der konfigurierte lokale Sprachweg muss tatsächlich über den Büro-AP laufen.
2. Pi-Port zunächst funktional gegenprüfen: expliziter Kontrollruf, echter Fahrkorb-Testruf, Operatorannahme, beide Sprachrichtungen, Rückruf und Ende. Ein Portierungsfehler darf nicht als Architekturfehler gewertet werden.
3. Die bisherigen **180-Sekunden-Referenzfenster** wiederholen. Für den frischen Vergleich A–B–B–A verwenden, A = ESP32, B = Pi; je Lauf mehrere identische Gespräche. Alte und neue Messungen nicht zu einem einzigen zeitgleichen Vergleich erklären.
4. Dauerlauf mit mindestens zwei Stunden je Ausführung. Bestehende Gesprächslimits identisch belassen; nötigenfalls wiederholte gleich lange Gespräche statt eines künstlich verlängerten Einzelgesprächs verwenden.
5. Gleiche gezielte Verzögerungen wiederholen, einschließlich 120 ms sowie der bereits in den bisherigen Tests verwendeten Störungen. Einspeisepunkt und Richtung dokumentieren. Geplante Störungsverluste und unerwartete Verluste getrennt ausweisen.
6. Fahrkorb-Neustart, Zentralen-Neustart/Dienstneustart und Netzwerkunterbrechung/-wiederkehr prüfen. Zeit bis zur tatsächlichen Ruf- und Sprachbereitschaft messen; nicht nur Netzwerk- oder Prozessstart zählen.
7. Mit demselben Headset und denselben Audiosequenzen akustisch prüfen: beide Richtungen, Satzanfänge, gleichzeitiges Sprechen und reale Wiedergabelücken. Reine Paketstatistik ersetzt diesen Schritt nicht.

Notruf und laufende Sprache haben Vorrang. Diagnose muss begrenzt bleiben; keine Heap-Vollanalyse, Netzwerkkonfiguration oder Firmwareänderung im aktiven Gespräch. Testgegenstelle und Zuordnung müssen die autorisierte Pilot-Testumgebung verwenden.

## Getrennte Messwerte

| Stufe | Messwerte |
|---|---|
| Fahrkorb → Zentrale | Empfangene Frames, Sequenzlücken/-verwerfungen, Mikrofonpuffer leer/voll, Alter und Übergabezeiten |
| Zentrale → Fahrkorb | Abgewiesene/fehlgeschlagene UDP-Abgaben; zusätzlich tatsächliche Fahrkorb-Empfangs- und Wiedergabezähler über bestehende Diagnose erfassen |
| Hetzner → Zentrale | RTP verloren/verspätet, Pufferverwerfungen, Resynchronisation, Eingangslücken |
| Zentrale → Hetzner | Abgabe-/Schreibfehler und Stau; tatsächliche Gegenstellen-Empfangswerte getrennt erfassen |
| Verarbeitung | 20-ms-Takt, verpasste Medienzeitpunkte, Pufferstände, gültige Mediengeneration und Freigabe |
| Speicher | ESP32: interner freier Heap, größter passender Block, Fehlreservierungen; Pi: Prozess-/Systemspeicher und Dienst-/OOM-Ereignisse. Diese Größen sind nicht direkt dieselbe Speicherart |
| Rufsteuerung | Aufbau, P100-Quittierung, Operatorannahme, echte Medienbereitschaft, Wiederholungen, Fehleranzeige und Wiederanlauf |
| Akustik | Häufigkeit und Dauer von Lücken, Satzanfänge, beide Richtungen und Überlappung beim gleichzeitigen Sprechen |

RTP-Verluste und verspätete Frames können sich überschneiden. Unterläufe verschiedener Stufen sind nicht addierbare Paketverluste. UDP-Abgabe ist keine Funkzustellbestätigung. Bei Kontextwechseln zurückgesetzte Zähler während des Gesprächs erfassen und vor Rufende sichern. Absolute Zahlen nur bei gleichen Messfenstern vergleichen; bei unterschiedlichen Dauern zusätzlich Bezug auf Laufzeit/Framezahl angeben.

## Bewertung

| Reproduzierbares Ergebnis | Zulässige Aussage |
|---|---|
| Pi stabil, ESP32 auffällig | Die getestete ESP32-Zentralenausführung ist der maßgebliche Unterschied. Die Architektur funktioniert mit Pi; die aktuelle ESP32-Ausführung benötigt weitere Änderungen oder einen Plattformwechsel |
| Beide auffällig | Gemeinsame Stufen und Pi-Port prüfen. Noch kein Nachweis einer grundsätzlich ungeeigneten Architektur |
| Beide stabil | Beide sind Kandidaten für weitere Belastungs-/Umgebungstests; frühere Fehler müssen nachvollziehbar eingegrenzt sein |
| ESP32 stabil, Pi auffällig | Pi-Port, Linux-Konfiguration und WLAN-Hardware prüfen; kein Beleg gegen das ESP32-Konzept |

Für eine positive Bewertung dürfen insbesondere keine unerklärten Reservierungs-/Verarbeitungsfehler, unbemerkten Audioausfälle, hängen gebliebenen Sitzungen oder falschen Bereitschaftsanzeigen übrig bleiben. Beobachtete Störungen und deren Auswirkung werden vollständig ausgewiesen. Erst Wiederholbarkeit und die Lokalisierung der Fehler erlauben eine Plattformentscheidung; ein einzelner erfolgreicher Lauf genügt nicht.

Vorhandene Referenzen: [SRAM- und Sprachmessungen](SRAM78.md), [Pi-Image-Prüfbericht](PI3_CENTRAL_TEST_REPORT.md), [Pi-Inbetriebnahme](PI3_CENTRAL_IMAGE.md).


## Ergänzung: PCMA83 vor dem Pi-Vergleich

Auf Benutzerwunsch wird zunächst eine neue ESP32-Reihe in allen vier Profilen mit PCMA (64 kbit/s je Richtung) auch auf der Fahrkorbverbindung geprüft. Firmware Zentrale 0.11.35 und Fahrkorb 0.11.23 verwenden dafür Stationsprotokollversion 3, 160 Audiobytes pro 20 ms und 162 Nutzbytes einschließlich Medien-Epoche. Intern bleiben I2S und Echokompensation bei 16 kHz. Die Authentifizierung bleibt unverändert.

Das bereits gebaute Pi-Image spricht noch Stationsprotokollversion 2 mit lokalem PCM. Es ist mit dem neuen PCMA-Fahrkorb absichtlich nicht kompatibel. Für einen direkten Vergleich mit PCMA83 muss der Pi-Port einschließlich des Images auf dasselbe Format angepasst und erneut geprüft werden. Historische PCM-Ergebnisse und neue PCMA-Ergebnisse getrennt ausweisen; WLAN-Schwankungen erlauben keine alleinige Ursachenzuordnung aus je einem Durchlauf.
