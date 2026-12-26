# Pi-Zentrale: LAN gegen WLAN, je zwei Stunden Sprachdatenverkehr

Der LAN-Lauf ist abgeschlossen: **24 Duplex-Gespräche mit je 300 Sekunden Referenzsignal, zusammen 7200 Sekunden**. Der WLAN-Vergleich umfasst dieselbe Nutzsignaldauer. Kontrollruf nach dem LAN-Lauf: **erfolgreich**, P100-Anläufe **1**. Das LAN-Ergebnis ist anhand der Geräte-, Quellsequenz- und Paketzeitdaten bewertet; ein akustischer Test fand mangels Headset nicht statt.

| Messwert über je zwei Stunden | Pi über Büro-WLAN | Pi über LAN |
|---|---:|---:|
| RTP bei Wiedergabe vermisst | 948 | 0 |
| RTP verspätet verworfen | 644 | 0 |
| RTP-Pufferüberläufe | 48 | 0 |
| RTP-Resynchronisationen | 80 | 0 |
| Leere Mikrofon-Puffer am Pi (Fahrkorb → Hetzner) | 135 | 136 |
| Wiedergabeunterläufe im Fahrkorb (Hetzner → Fahrkorb) | 83 | 5 |
| Mikrofon-Pufferüberläufe am Pi | 31 | 0 |
| Wiedergabeverwerfungen im Fahrkorb | 18 | 0 |
| Lokale Sequenzlücken am Pi | 0 | 184 |
| Lokale Sequenzablehnungen am Pi | 0 | 183 |
| Lokale Sendefehler am Pi | 0 | 0 |
| Verpasste 20-ms-Medientermine am Pi | 0 | 0 |
| Linux UDP-Empfangspufferfehler | 0 | 0 |
| Linux UDP-Sendepufferfehler | 0 | 0 |

**Bewertung:** Die Richtung Hetzner → Pi → Fahrkorb weist im LAN-Lauf 0 RTP-Wiedergabeverluste und 5 Fahrkorb-Unterläufe auf; im WLAN-Lauf waren es 948 und 83. Auf der Gegenrichtung bleiben 136 leere Mikrofon-Pufferfächer am Pi gegenüber 135 im WLAN-Lauf. Der Gesamtsprachweg ist deshalb weiterhin nicht vollständig lückenfrei. Der LAN-Vergleich trennt den Funkanteil des Pi heraus; den noch drahtlosen Fahrkorb sowie dessen WLAN-/AP-/Empfangspfad trennt er nicht weiter auf.

## Aufbau und Vergleichbarkeit

Nur die Netzanbindung des Pi wurde geändert: Pi 3 B jetzt **eth0, 100 Mbit/s, Vollduplex**, WLAN-Radio deaktiviert. Zieladresse bleibt 192.168.1.49. Fahrkorb 192.168.1.53 weiterhin am selben Büro-WLAN. Router/DSL und Hetzner-Pilotzentrale bleiben gleich; **dies ist keine vollständig drahtgebundene Fahrkorbverbindung**. Die Routen zum Fahrkorb und zum Pilotserver wurden vor jedem Gespräch auf eth0 geprüft. LAN bleibt anschließend aktiv; das bisherige WLAN-Profil ist für einen späteren Rückwechsel erhalten.

Pi-Zentrale Pi3-Central-0.1.1, Fahrkorb 0.11.22, lokales PCM mit 256 kbit/s je Richtung und extern PCMA mit 64 kbit/s über verifizierte WSS-Verbindung. Service-AP und Display aus, Web-UI aktiv, Simulator aus. Keine Änderungen an Firmware, Sprachcodecs, Puffergrößen oder produktiver Serververarbeitung. Der Server-Quellhash und das Containerimage stimmen mit dem WLAN-Lauf überein. Die private Software-Gegenstelle sendet in jedem Fenster dieselbe Referenzfolge; ihre Speicherung abgeschlossener Aufzeichnungen ist begrenzt. Es gab keinen öffentlichen Telefonanruf.

Eine zunächst ungültige Prioritätsangabe beim Anlegen des LAN-Profils wurde vor der Messung korrigiert; der Dienst wurde unmittelbar wieder bereitgestellt. Der erfolgreiche Wechsel und die Medienbereitschaft wurden vor dem ersten gewerteten Fenster geprüft. Während der Messung gab es keine absichtlichen Neustarts. Uptime über die Fenster monoton: Pi **True**, Fahrkorb **True**; Medienepoch in allen Gesprächen stabil: **True**.

## Bedeutung der Zähler

RTP-Wiedergabeverluste, verspätete Frames und Überläufe überschneiden sich; ihre Summe ist **keine physische Paketverlustzahl**. Externe Sprachdaten werden über TCP/WSS transportiert, können aber zu spät für die Echtzeitwiedergabe eintreffen. Ein leeres Mikrofon-Eingangspufferfach am Pi betrifft Fahrkorb → Pi → Hetzner und kann eingefügte Stille verursachen. Ein Wiedergabeunterlauf im Fahrkorb betrifft die Gegenrichtung. Ein Überlauf bezeichnet hier eine volle fest begrenzte Audio-Warteschlange, keinen fehlgeschlagenen Linux-Speicherzugriff.

Die Zählerintervalle enthalten kurze Vor- und Nachläufe des 300-s-Referenzsignals. Insgesamt wurden 360000 Quellframes geprüft; alle Referenzindexfolgen vollständig: **True**. Am Software-Empfänger beobachtete ausgehende RTP-Sequenzlücken: **0**. Fortlaufende RTP-Sequenzen beweisen keine lückenfreie Mikrofonaufnahme, weil auch Ersatzstille reguläre RTP-Sequenznummern erhält. Größte eigene Sendepause der Testquelle: **71.61 ms**.

## Zeitspuren und Ressourcen

Der Header-Mitschnitt wurde erst nach Ende der Sprachmessung übertragen und anhand seiner vollständigen Geräte-Prüfsumme verifiziert. Er enthält ausschließlich öffentliche Paketköpfe und Zeitangaben. Capture-Drops laut Kernel: **57**. Auch eine erfolgreiche Prüfsummenprüfung ersetzt keine Abdeckungsprüfung. Für die folgenden Zeitmaxima werden Fenster mit nicht ausgeglichenen beobachteten Vorwärtslücken/älteren Ankünften in einer der lokalen Richtungen ausgeschlossen: **endurance_00, endurance_01**. Dort könnten Beobachtungslücken eine Sendepause vortäuschen. Die Geräte-/Audiozähler aller 24 Fenster bleiben gewertet. PC-/Pi-Uhrversatz wurde separat gemessen und bei der Zuordnung berücksichtigt; keine Systemuhr wurde verändert.

Größte am Pi-Kernel beobachtete lokale Audio-Ankunftspause Fahrkorb → Pi in den verbleibenden Fenstern: **280.89 ms**; zwischen nach öffentlicher Header-Reihenfolge neuen Audioframes: **280.89 ms**. Größte lokale Audio-Sendepause Pi → Fahrkorb: **32.16 ms**. Nachträglich eingetroffene ältere Protokollsequenzen im gesamten Mitschnitt: **52** in Richtung Pi, **0** in Gegenrichtung. Die separate Reihenfolgeauswertung verwendet einen fortlaufenden höchsten Sequenzstand und zählt ältere Ankünfte nach Paketart; sie ersetzt keine Authentifizierungsprüfung. Anwendung und deren Zähler bleiben maßgeblich. Eine vorauseilende Sequenzlücke mit später eintreffenden älteren Paketen ist ein Hinweis auf Umordnung und nicht automatisch physischer Paketverlust. Einzelereignisse stehen in der Header-Auswertung.

Die älteren beobachteten Ankünfte betreffen Audioframes. Der Anwendungszähler meldet mit **183** mehr Sequenzablehnungen als die Header-Auswertung mit **52** älteren Ankünften. Diese Werte werden nicht gleichgesetzt. Zusätzlich zu Aufzeichnungsabdeckung und leicht verschiedenen Zählerintervallen ist damit der Weg vom Kernel-Mitschnitt bis zur UDP-Anwendungsübergabe noch nicht vollständig erklärt; eine ausschließliche Zuordnung aller Ablehnungen zum Funk wäre nicht belegt. Am Pi bestehen zugleich weiterhin lokale Ankunftspausen, während sein externer RTP-Puffer im LAN-Lauf unauffällig blieb. Die fünf Fahrkorb-Unterläufe liegen in Fenster 18; dessen größte beobachtete Pi-Audiosendepause ist separat ausgewiesen und kann mit der lokalen Zustellung beziehungsweise Fahrkorb-Empfangsverarbeitung verglichen werden.

Pi-Prozess RSS **23.25–23.34 MiB**, mindestens **781.08 MiB** System-RAM verfügbar. Diese Linux-Werte sind nicht mit internem SRAM eines ESP32 gleichzusetzen. USB-Diagnosewiederholungen: **0**. Die ursprüngliche maximale Gesprächsdauer wurde nach der Messung wiederhergestellt, Fahrkorb-Konfiguration blieb unverändert. Private Gegenstelle entfernt, Diagnose beendet, Archiv und enthaltene Dateien gegen vollständige Prüfsummen geprüft.

## Aussagegrenzen

Der LAN-Test prüft Netztransport, Taktung und digitale Wiedergabepuffer auch ohne Headset sinnvoll. Der Fahrkorb liefert dabei sein Umgebungsmikrofon; der früher eingespeiste akustische Uplink-Testinhalt fehlt. Datenformat und nominale Datenrate sind gleich, der tatsächliche Audioinhalt ist es nicht. Lautsprecher, Mikrofon, Echoverhalten, subjektive Verständlichkeit und abgeschnittene Satzanfänge benötigen weiterhin einen akustischen Test mit Wiedergabe und Aufnahme an beiden Enden. Im WLAN-Lauf war zudem die spätere Headset-Aufnahme ausgefallen; beide Läufe dürfen daher nicht als voll akustisch qualifiziert verglichen werden.

Es handelt sich um zeitlich aufeinanderfolgende Messungen bei nicht kontrolliertem Büro-Fremdverkehr, keinen randomisierten Wechseltest. Die Messdiagnostik war beim WLAN-Lauf teilweise umfangreicher; frühere Beobachtungslücken sind dort dokumentiert. Die LAN-Messung verwendet durchgehend die begrenzte Speicherung abgeschlossener Referenzspuren; beim WLAN-Lauf wurde diese Begrenzung erst nach acht Fenstern eingeführt. Als ergänzender Vergleich umfassen die letzten 16 Fenster deshalb je 80 Minuten mit begrenzter Speicherung: RTP-Wiedergabeverluste WLAN **108**, LAN **0**; leere Pi-Mikrofonpuffer **101 / 94**, Fahrkorb-Unterläufe **47 / 5**. Das ist weiterhin kein zeitgleicher oder randomisierter Versuch. Ein besseres LAN-Ergebnis würde den Pi-WLAN-Anteil unter diesen Bedingungen stützen, aber weder einen bestimmten AP-/Treiberfehler beweisen noch eine Freigabe für SPE/4G oder die Serien-Notruffunktion ersetzen.

Nachweise: [Vergleichs-CSV](../tmp/service_web23/pi86/comparison.csv), [LAN-Einzelfenster](../tmp/service_web23/pi86/endurance.csv), [LAN-Zusammenfassung](../tmp/service_web23/pi86/summary.json), [Header-Reihenfolge und Zeiten](../tmp/service_web23/pi86/header-timing-analysis.json), [WLAN-Bericht](PI85_ENDURANCE.md).

Im 18. LAN-Fenster mit fünf Fahrkorb-Unterläufen betrug die größte erfasste Pi-Audiosendepause 28,50 ms, die größte Fahrkorb-Audio-Ankunftspause am Pi 280,89 ms. Der Pi meldete in diesem Fenster keine verpassten Medientermine und keine RTP-Wiedergabeverluste. Das stützt die weitere Untersuchung der lokalen Fahrkorb-Strecke einschließlich WLAN/AP und Empfangsverarbeitung; die zeitliche Auflösung der Geräteabfragen erlaubt keine vollständig framegenaue Zuordnung jeder Unterlaufmeldung.
