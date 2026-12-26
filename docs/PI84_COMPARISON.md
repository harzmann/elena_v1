# Vergleichsmatrix: ESP32 256 / ESP32 64 / Pi3B 256 kbit/s

Copyright (c) 2026 Jörg Harzmann.

Die Bitrate bezeichnet die lokale Sprachverbindung zwischen Fahrkorb und Zentrale: PCM16 kHz/16 Bit mit 256 kbit/s oder PCMA8 kHz/8 Bit mit 64 kbit/s je Richtung. Der externe Sprachweg zur Hetzner-Pilotzentrale verwendet in allen Reihen PCMA mit 64 kbit/s.

Je Matrixzeile: 180 Sekunden identische Referenzsequenzen im Vollduplex, jeweils 9.000 Quellframes. Zähler umfassen den kurzen Vor-/Nachlauf. Die acht ESP-Zeilen stammen aus den früheren Messungen; die Pi-Zeile ist der erste vollständige neue Pi-Lauf. Weitere Pi-Fenster nach Neustarts stehen separat darunter. Das ist kein zeitgleich randomisierter A/B/A-Vergleich.

| Zentrale / lokale Rate | Profil | Reservierungsfehler | RTP verloren / spät / Überlauf | Unterläufe Zentrale / Fahrkorb | Lokaler Puffer verworfen Zentrale / Fahrkorb | Lokale TX-Fehler* |
|---|---|---:|---:|---:|---:|---:|
| ESP32 / 256 | Standard (Display/AP/Web) | 2 | 0 / 0 / 0 | 0 / 1 | 0 / 0 | 2 |
| ESP32 / 256 | Nur Web-UI | 0 | 44 / 14 / 3 | 6 / 15 | 1 / 6 | 16 |
| ESP32 / 256 | AP + Web, ohne Display | 0 | 0 / 0 / 0 | 0 / 0 | 0 / 0 | 0 |
| ESP32 / 256 | Ohne Display/AP/Web | 0 | 82 / 10 / 8 | 3 / 11 | 0 / 12 | 25 |
| ESP32 / 64 | Standard (Display/AP/Web) | 13 | 0 / 0 / 0 | 1 / 5 | 0 / 0 | 4 |
| ESP32 / 64 | Nur Web-UI | 0 | 6 / 6 / 0 | 0 / 0 | 0 / 0 | 0 |
| ESP32 / 64 | AP + Web, ohne Display | 0 | 10 / 10 / 0 | 3 / 6 | 0 / 1 | 4 |
| ESP32 / 64 | Ohne Display/AP/Web | 0 | 13 / 13 / 0 | 0 / 1 | 0 / 0 | 0 |
| Pi3B / 256 | Ohne Display/AP, mit Web | n. v. | 8 / 5 / 1 | 0 / 1 | 0 / 0 | 0 |

RTP-verloren und -spät können denselben Frame betreffen und dürfen nicht addiert werden. Pufferunterläufe und RTP-Fristverluste sind ebenfalls keine disjunkten Fehler. *ESP-TX zählt abgelehnte Audioabgaben; Pi-TX zählt unmittelbare UDP-Ausnahmen aller Stationstelegramme. Weder Zähler beweist die Funkzustellung. Für den Pi werden zusätzlich Linux-UDP-Pufferfehler ausgewiesen. n. v. bedeutet: kein unmittelbar vergleichbarer ESP-DMA-Allokationszähler unter Linux.

## Pi-Wiederholungen und Wiederanlauf

Gemessen auf echtem Raspberry Pi 3 Model B Rev1.2, WLAN wlan0 über Büro-AP, LAN eth0 getrennt. Fahrkorb unverändert0.11.22; lokales Stationsprotokoll2/PCM256. Pi-Zentralendienst0.1.1 nach korrigiertem Rückrufablauf. Display und Service-AP aus, Web-UI an. Es ist kein RT3070 angeschlossen.

| Pi-Fenster | Audio s | RTP verloren / spät / Überlauf | Unterläufe Pi / Fahrkorb | Lokaler Puffer verworfen Pi / Fahrkorb | Verpasste Medien-Zeitpunkte |
|---|---:|---:|---:|---:|---:|
| baseline | 180 | 8 / 5 / 1 | 0 / 1 | 0 / 0 | 0 |
| after_cabin_restart | 180 | 0 / 0 / 0 | 0 / 0 | 0 / 0 | 0 |
| after_service_restart | 180 | 2 / 2 / 0 | 2 / 0 | 0 / 0 | 0 |
| after_pi_reboot | 180 | 2 / 2 / 0 | 3 / 0 | 0 / 0 | 0 |

Die Neustarts wurden jeweils im kontrollierten Leerlauf zwischen eigenen Pilot-Testanrufen durchgeführt. Für jedes Fenster mussten Pilot, Fahrkorb, AEC, Operator- und Vollduplex-Freigabe wieder vorhanden sein. Die Bedienoberfläche wies Konfigurationsänderungen während Sprache ab. Die normale Gesprächsgrenze wurde für die Messfenster vorübergehend erhöht und danach wiederhergestellt. Das sind keine Unterbrechungstests mitten in einem echten Notruf.

## Speicherwerte

ESP: freier interner Heap in KiB; keine PSRAM-Werte. Live-Sprachwerte sind Stichproben, keine garantierten absoluten Minima. Die SDK-Summe regionaler Mindeststände ist kein gleichzeitig gemessener Gesamtheap und wird hier nicht als Sprach-Minimum verwendet.

| ESP-Rate | Profil | Leerlauf frei KiB | Sprache frei min–max KiB |
|---|---|---:|---:|
| 256 | Standard (Display/AP/Web) | 27.8 | 16.7–29.0 |
| 256 | Nur Web-UI | 67.7 | 57.4–68.9 |
| 256 | AP + Web, ohne Display | 61.9 | 56.5–62.8 |
| 256 | Ohne Display/AP/Web | 72.7 | 63.0–73.4 |
| 64 | Standard (Display/AP/Web) | 27.8 | 26.1–29.1 |
| 64 | Nur Web-UI | 67.7 | 62.1–69.5 |
| 64 | AP + Web, ohne Display | 61.4 | 59.2–63.2 |
| 64 | Ohne Display/AP/Web | 72.6 | 63.2–73.5 |

Pi-Ausgangslauf: Zentralenprozess RSS 23.3–23.3 MiB; Linux MemAvailable 813.6–833.4 MiB. Diese Größen sind kein ESP-SRAM-Äquivalent.

## Befund und Vergleichsgrenzen

Auch auf dem Pi treten im ersten Referenzfenster RTP-Fristverluste und eine Fahrkorb-Wiedergabelücke auf. Die verbleibenden Sprachprobleme sind damit nicht ausschließlich der ESP32-Zentrale zuzuordnen. Der gemeinsame WLAN-/Internet-/Serverpfad und die unveränderte Fahrkorbsprechstelle bleiben zu untersuchen. Die internen WLAN-Sendepuffer-Reservierungsfehler der ESP-Standardprofile sind ein zusätzliches, getrenntes Problem.

Das nächstliegende ESP-Profil zum aktuellen Pi ist ohne Display und AP, mit Web-UI. AP-Profile sind kein direkter Vergleich: Am ESP teilen AP und STA ein Funkgerät; am Pi ist aktuell überhaupt kein AP aktiv. Der ESP-Aufzugssimulator und seine Telemetrie waren vorhanden, aber während Notruf gehalten; auf dem Pi laufen diese Simulator-/Telemetriedienste nicht. Die Plattformen sind deshalb im Gesamtaufbau und nicht als isolierte CPU-Messung zu bewerten.

Historische WLAN-Zeitpunkte unterscheiden sich. Auch die Standard-Wiederholung des alten ESP256-Laufs zeigte andere Fehlerzahlen. Einzelne fehlerfreie dreiminütige Fenster oder geringere Zählerstände belegen weder eine dauerhafte Lösung noch eine Serienfreigabe für SPE/4G. Es wurde kein zweistündiger Dauerlauf durchgeführt.

## Vorher behobener Pi-Portierungsfehler

Das ursprüngliche Image0.1.0 konnte den ersten realen Rückruf vor der Medienfreigabe beenden. Eine Schleifeniteration zwischen angenommenem SIP-INVITE und ACK startete fälschlich den ausgehenden P100-Ablauf. Der korrigierte Port hält den eingehenden Kontext bis zum ACK; Operator- und Medienfreigaben bleiben erhalten. Die ursprüngliche Fassung scheitert im gezielt verschachtelten Regressionstest, die neue besteht auf PC und echtem ARM-Pi. Zwölf Python-Tests bestehen ebenfalls. Native Testprüfungen bleiben nun auch bei NDEBUG aktiv. Dieser Portierungsbefund wird nicht als RTP-Paketverlust der Matrix verbucht.

Installiert wurde ein geprüftes Runtime-Update mit vollständigen Quellen und drei fertigen ARMv7-Bibliotheken. Alle87 ausgelieferten Dateien wurden nach Aktivierung zurückgelesen und verglichen. Der bisherige App-Stand liegt unverändert als Rückfallstand auf dem Pi. Das ursprünglich erzeugte komprimierte Image82 bleibt ein älteres, getrenntes Artefakt; es enthält dieses Runtime-Update nicht automatisch.

## Aufnahmen und Quellenprüfung

| Pi-Fenster | Kandidaten fehlender Energie zum Fahrkorb ms | Zum Pilot ms | Globale Rückkanal-Ausrichtung brauchbar | Maximaler Quell-Sendeabstand ms |
|---|---:|---:|---|---:|
| Ausgangslauf | 60 | 240 | nein | 62.0 |
| Nach Fahrkorb-Neustart | 0 | 0 | nein | 26.8 |
| Nach Dienst-Neustart | 40 | 140 | ja | 25.5 |
| Nach Pi-Neustart | 40 | 280 | ja | 55.0 |

Automatische Kandidaten aus dem Vergleich bekannter Sequenzen sind keine Sprachqualitätsfreigabe. Die globale Rückkanal-Ausrichtung war im Ausgangslauf und nach Fahrkorb-Neustart nicht brauchbar; deren lokale Periodenauswertung ist entsprechend eingeschränkt. Die PC-Aufnahme meldete in allen Fenstern keine Über-/Unterläufe.

Alle vier Quellfenster enthalten exakt9.000 fortlaufende Frameindizes0 bis8.999 über jeweils179,98 Sekunden zwischen erstem und letztem Frame. Im letzten SIP-Sitzungsverlauf ist ein Clock-Slip protokolliert. Innerhalb des zugehörigen Quellfensters gab es jedoch keine übersprungenen Indizes und keinen entsprechend verlängerten Zeitablauf; der maximale Sendeabstand betrug55,0ms. Ein Clock-Slip innerhalb dieser Referenzsequenz hätte laut Quellsteuerung Indizes übersprungen. Der Sitzungszähler wird deshalb als Vor-/Nachlaufereignis dokumentiert, nicht als zusätzlicher Fehler des Pi-Sprachfensters. [Quellenprüfung](../tmp/service_web23/pi84/source-pacing-analysis.json), [Aufnahmeauswertung](../tmp/service_web23/pi84/recorded-path-analysis.json).

In allen vier Pi-Fenstern blieben Prozesskennung und Medien-Epoche stabil. Es wurden keine verpassten Medien-Zeitpunkte, unmittelbaren lokalen UDP-Sendeausnahmen, Linux-UDP-Empfangs-/Sendepufferfehler oder Linux-UDP-MemErrors gezählt. Das beweist keine fehlerfreie Funkzustellung; insbesondere traten trotzdem RTP-Fristverluste und lokale Unterläufe auf.

## Prüfablauf und abschließender Zustand

Der Pi-Neustart wurde über eine geänderte Linux-Bootkennung bestätigt. Der erste Prüflauf hatte eine alte Bereitschaftsantwort vor dem Herunterfahren gelesen. Seine drei abgeschlossenen Sprachfenster wurden erhalten; ausschließlich das noch fehlende Fenster nach dem tatsächlichen Neustart wurde mit identischen Referenzdateien nachgeholt. Beide ursprünglichen Serverarchive und eine zusammengeführte Prüfsummenliste bleiben erhalten. [Zusammenführung](../tmp/service_web23/pi84/combined-evidence-manifest.json).

Der abschließende P100-Typ-3-Test war beim ersten Versuch erfolgreich; der gespeicherte Serverdatensatz enthält das erwartete Telegramm und ein reguläres Gesprächsende. Die privaten Testgegenstellen wurden entfernt. Maximale Gesprächsdauer180s, Vollduplex und Fahrkorbziel wurden auf ihre ursprünglichen Werte zurückgestellt. Pi0.1.1 bleibt bereit und aktiv, die ESP32-Zentrale bleibt im Bootloader angehalten, damit Adresse und Pilotkennung nicht doppelt verwendet werden. [Abschlussstatus](../tmp/service_web23/pi84/final-status.json).

## Nachweise

[Vergleich CSV](../tmp/service_web23/pi84/comparison.csv), [Vergleich JSON](../tmp/service_web23/pi84/comparison.json), [Pi-Rohdaten](../tmp/service_web23/pi84/result.json), [ESP256](SRAM78.md), [ESP64](PCMA83.md). Private Zugangsdaten, Register, Originalsicherungen und Buildbelege bleiben außerhalb des Repositorys.

## Ergänzender Pi-Dauerlauf

Der [zweistündige Transport-Dauerlauf](PI85_ENDURANCE.md) ergänzt diese Kurzfenster um 24 Gespräche à fünf Minuten. Die Pi-Prozesse blieben stabil; RTP-Wiedergabefehler und lokale Unterläufe bestehen weiter. Nachgewiesen sind lokale Zustellungsverzögerungen und die Reaktion begrenzter Audiopuffer. Die spätere akustische Aufnahme ist wegen eines Nullsignals im PC-Aufnahmeweg nur teilweise auswertbar. Wegen anderer Messdauer und Funkbedingungen ergibt sich daraus keine randomisierte Rangfolge Pi gegen ESP32.
