# ELENA V0.11.9: Verbundbetrieb und USB-Konfiguration

## Konfigurationstool

Bei einer angeschlossenen Zentrale wird **PC-IP (Zentrale)** deaktiviert, sobald unter **Zentrale: Simulator / ELENA → Sprachverbindung** die Auswahl **ELENA über Internet** aktiv ist. Das gilt auch beim Einlesen gespeicherter Einstellungen und beim Import eines ELENA-Gerätezugangs. Die bisherige PC-IP bleibt im Formular erhalten. Beim Speichern des Internetprofils wird dieses unbenutzte Feld nicht an das Gerät übertragen. Nach dem Wechsel zu **Labor-PC** oder **Direktverbindung (VPN)** ist es wieder bearbeitbar. Bei Sprechstellen wird das ausschließlich für die Zentrale bestimmte Feld ebenfalls deaktiviert.

Unter dem **Verbundschlüssel** steht der zuletzt vom verbundenen Gerät gemeldete Speicherstatus:

| Anzeige | Bedeutung |
|---|---|
| Im Gerät gespeichert: ja | Das Gerät meldet einen hinterlegten Schlüssel. Der Schlüssel selbst wird nicht ausgelesen. |
| Im Gerät gespeichert: nein | Das Gerät meldet keinen hinterlegten Schlüssel. |
| Speicherstatus im Gerät: unbekannt | Die gelesene Firmwareantwort enthält keine entsprechende Angabe. |
| Kein Gerät verbunden | Es liegt keine aktuelle USB-Gerätezuordnung vor. |

Bei einer Eingabe erscheint zusätzlich **„Feldeingabe wird beim Speichern übertragen.“** Diese Eingabe verändert den angezeigten Speicherstatus noch nicht. Ein leeres Feld behält einen vorhandenen Geräteschlüssel bei. Nach **Speichern + Neustart** erneut **Verbinden / Lesen** wählen, um den gespeicherten Zustand zu bestätigen. **Status lesen** aktualisiert den Hinweis ebenfalls, sofern die Firmware die Angabe liefert.

Auf Zentrale, Fahrkorb und Maschinenraum denselben einmal erzeugten Schlüssel verwenden. Die Anzeige bestätigt dessen Vorhandensein im jeweiligen Gerät; sie vergleicht nicht die geheimen Schlüssel mehrerer Geräte miteinander.

## Firmwarekorrektur der Zentrale

Im Verbundbetrieb konnte die Zentrale mit V0.11.8 nach Eintragen des Verbundschlüssels wiederholt neu starten. Am betroffenen Gerät wurde folgende Meldung aufgezeichnet:

`Stack canary watchpoint triggered (loopTask)`

Die lokale Netzwerkfunktion reservierte große SIP- und RTP-Empfangspuffer auf dem Task-Stack. Beim zusätzlich aktiven Empfang und der Authentifizierung von Sprechstellenpaketen reichte die Stackreserve nicht mehr aus. V0.11.9 legt die beiden begrenzten Datagrammpuffer sowie die temporären Empfangspaket-/Audiostrukturen als feste, ausschließlich von `loopTask` verwendete Speicherbereiche an. Paketgrößengrenzen und Verarbeitung bleiben erhalten.

Die USB-Statusantwort ergänzt `loop_stack_min_free_bytes`: die kleinste seit Taskstart beobachtete freie Stackreserve in Bytes. Dieser Wert darf im laufenden Betrieb sinken; er beschreibt den bisherigen Höchstverbrauch und steigt nicht nach jedem Funktionsaufruf wieder an. Auf SD wird zusätzlich der Neustartgrund als `reset_reason` protokolliert.

## Bildausgabe der Zentrale

Die Zentrale verwendet zwei vollständige RGB-Bildspeicher des Displaytreibers. Gezeichnet wird unmittelbar in den gerade freien Speicher. Erst ein vollständig gezeichnetes Bild wird zur Anzeige angemeldet; der vorherige Bildspeicher wird erst nach dem Freigabeereignis des Treibers wieder beschrieben. Damit entfällt das Kopieren eines vollständigen Bildes in den gleichzeitig ausgelesenen Anzeigespeicher.

Jedes Bild erhält einen vollständigen Hintergrund über alle 800 × 480 Pixel. Das umfasst auch die Zwischenräume, runden Ecken und den unteren Rand der Navigationsleiste. Ein nur bis Zeile 420 gelöschter Hintergrund ließ diese Bereiche vom vorherigen Inhalt des jeweiligen Bildspeichers abhängen und konnte dort als Blinken sichtbar werden.

Bei einer verzögerten Freigabe bleibt das vorhandene Bild stehen, bis der Treiber den Speicher sicher freigibt. Mikrocontroller, Kommunikation und Simulator laufen weiter. Die USB-Diagnose zeigt unter `display` die Felder `framebuffers=2`, `zero_copy=true`, `frame_swaps`, `rgb_sync_timeouts` und `rgb_errors`.

Das Zentralen-SDK wird mit 64-Byte-Daten-Cachezeilen gebaut. Diese Einstellung ist für den verwendeten RGB-Bounce-Pufferbetrieb laut [Espressif LCD-FAQ](https://docs.espressif.com/projects/esp-faq/en/latest/software-framework/peripherals/lcd.html) erforderlich. Die Firmware verweigert die Kompilierung mit einer abweichenden Cachezeilengröße. Unter `display.data_cache_line_bytes` wird die im SDK kompilierte Einstellung angezeigt. Die Fehlerzähler erfassen Treiber-API-Fehler und Freigabe-Timeouts; sie sind keine automatische Erkennung jeder sichtbaren Bildstörung.

Für gezielte Servicetests unterstützt der USB-Befehl `display_diagnostic` zusätzlich `pclk_hz` als Ganzzahl zwischen 8.000.000 und 16.000.000. Der angeforderte Pixeltakt wird vom Treiber beim nächsten geeigneten Bildwechsel übernommen und unter `display.pixel_clock_hz` ausgewiesen; der Hardwareteiler kann runden. Diese Diagnosevorgabe wird nicht gespeichert und endet beim Neustart. Während eines aktiven Rufs ist der Befehl gesperrt.

WLAN-Zugang, Verbundschlüssel, Gerätezugang, Netzwerkeinstellungen und Telemetriepuffer werden durch das normale Schreiben der drei Firmwaredateien nicht gelöscht. Der Internet-/RTC-Abgleich und die Zeitsperren für Simulator und Telemetrie bleiben enthalten.

## Aktualisieren und prüfen

1. Das vollständige Paket entpacken und **ELENA-Konfiguration/ELENA-Konfiguration.exe** starten. Der Ordner `_internal` gehört zur Anwendung.
2. Für den Neustartfehler die Zentralen-Firmware V0.11.9 mit der Rolle **zentrale** auf das richtige USB-Gerät schreiben. Beim normalen Update bleibt der NVS-Konfigurationsbereich erhalten.
3. Zentrale und Fahrkorb gleichzeitig versorgen. Nach dem Start muss die Zentrale WLAN-Verbindung und eine gültige Uhrzeit erhalten. Der Fahrkorb muss die tatsächliche IP-Adresse der Zentrale als Ziel verwenden.
4. Unter **Status lesen** kontrollieren: `configured=true`, `fahrkorb.online=true` sowie `link_auth_errors=0`. Die Laufzeit `uptime_ms` muss kontinuierlich steigen. Die Stackreserve steht unter `loop_stack_min_free_bytes`.
5. Den Aufbau mit aktivem Simulator und Telemetrie über mehrere Minuten beobachten. Die Anzeige muss ruhig bleiben und die Sprechstellenverbindung bestehen bleiben.
6. Diagnoseereignisse über **SD-Log exportieren** auslesen. Weitere Hinweise zu Zeitabgleich und Protokollierung stehen in [SOFTWARE_V11_8.md](SOFTWARE_V11_8.md).

Die Sprechstellen bleiben beim kompatiblen Versionsstand V0.11.7. Für diese Zentralenkorrektur ist ihre vorhandene Firmware weiterhin geeignet. Das Windows-Tool trägt V0.11.9. Tatsächliche Geräte- und Softwareprüfungen liegen im Paket unter `Pruefungen/`.

## Zwischenprüfung am vorhandenen Aufbau am 15.12.2026

Dieser erste Messlauf verwendete noch ein SDK mit 32-Byte-Daten-Cachezeilen. Trotz der nachstehenden bestandenen technischen Prüfungen meldete der Anwender weiterhin Bildstörungen. Er stellt deshalb keine optische Freigabe der abschließenden Firmware dar. Die anschließende SDK-Korrektur auf 64-Byte-Cachezeilen muss separat am Gerät geprüft werden.

Die Zentrale wurde aktualisiert und alle drei geschriebenen Flashbereiche wurden bytegleich zurückgelesen. Die öffentliche Konfiguration einschließlich der Angaben zu gespeicherten Geheimnissen blieb unverändert. Im anschließenden siebenminütigen Messlauf stieg die Laufzeit durchgehend an; der gekoppelte Fahrkorb blieb nach der Startphase durchgehend online. Authentifizierungsfehler, RGB-Synchronisationsfehler und USB-Lesewiederholungen: jeweils 0. Die kleinste gemessene freie Loop-Stackreserve betrug 3.264 Byte.

Simulator, Telemetrie, Bildaktualisierung und Eingangsabfrage waren gleichzeitig aktiv. Am Ende des Messlaufs meldete der Simulator 20 Fahrten; 29 neue Telemetriemeldungen waren quittiert. RTC und NTP waren synchron. Die beiden RGB-Bildspeicher und ihre Wechsel waren per USB-Diagnose aktiv nachgewiesen. Der Zustand der physischen Anzeige wird getrennt im Gerätebericht unter `visual_confirmation` festgehalten; technische Zähler ersetzen keine optische Beurteilung.

122 Hosttests liefen ohne Fehler durch, ein Test wurde übersprungen. Hinzu kamen 10.004 Prüfungen der Bildspeicherübergabe und 42 Grafikprüfungen über alle sechs Zentralenseiten. Der Grafiktest reproduziert die zuvor vom Speicherinhalt abhängigen Hintergründe und prüft nach der Korrektur gleiche vollständige Bilder aus unterschiedlichen Anfangsinhalten sowie nach allen Seitenwechseln. Die gebaute Windows-EXE bestand ihre Start-, Oberflächen-, Icon- und Loopback-Prüfungen; alle drei Firmwaredateisätze und die vollständige Windows-Anwendung wurden gegen den aktuellen Quellstand und vollständige Prüfsummen geprüft.

Die Maschinenraum-Hardware war nicht verfügbar. Ein tatsächlicher Notruf oder eine akustische Abnahme waren nicht Teil dieses Messlaufs.

## Geräteprüfung mit 64-Byte-Cachezeilen

Die anschließend vollständig neu aufgelöste SDK-Konfiguration meldet 64-Byte-Daten-Cachezeilen bei 32 KiB Datencache. Die neu gebaute und aufgespielte Zentrale bestätigt `data_cache_line_bytes=64`, zwei RGB-Bildspeicher und den unveränderten angeforderten Pixeltakt von 16 MHz. Alle drei Flashbereiche wurden erneut bytegleich zurückgelesen; die öffentliche Gerätekonfiguration blieb erhalten.

Im siebenminütigen Messlauf blieben Fahrkorbverbindung, Simulator, Telemetrie, Bildaktualisierung und Eingangsabfrage aktiv. Kein beobachteter Neustart, keine Authentifizierungsfehler, keine USB-Lesewiederholungen und keine gemeldeten Treiberfehler oder Freigabe-Timeouts. Die kleinste freie Loop-Stackreserve betrug 3.248 Byte. Am Ende waren 20 Simulatorfahrten und 33 quittierte Telemetriemeldungen gemeldet.

Während dieses Laufs wurden zusätzlich 508.558 Byte SD-Diagnoseprotokoll über USB exportiert. Der Bildzähler stieg dabei von 492 auf 749; Simulator und Kommunikation liefen weiter. Neustartgrund und Firmwareversion waren im exportierten Protokoll vorhanden. Ungültige Diagnose-Pixeltakte wurden anschließend abgewiesen, ohne den angeforderten 16-MHz-Takt zu verändern.

Die optische Rückmeldung zur abschließenden 64-Byte-Fassung steht noch aus. Das Auslieferungspaket wird erst nach Bestätigung einer ruhigen Anzeige gepackt. Der Gerätebericht trennt technische Prüfung und optische Bestätigung.
