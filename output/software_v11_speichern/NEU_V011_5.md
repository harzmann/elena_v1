# ELENA V0.11.5 – Gemeinsame Speicherleiste und RGB-Anzeige

## Konfiguration senden

Die gemeinsame Schaltfläche **Speichern + Neustart** steht im Reiter **USB-Konfiguration** oben rechts neben **Trennen**, oberhalb der Einstellungs-Tabs. Sie bleibt beim Wechsel zwischen **Gerät / Audio**, **Netzwerk** und **Zentrale: Simulator / ELENA** sichtbar. Die bisherigen Speichern-Schaltflächen innerhalb der einzelnen Bereiche entfallen.

1. COM-Port wählen und **Verbinden / Lesen** anklicken.
2. Einstellungen in den gewünschten Bereichen ändern. Beim Wechsel der Tabs bleiben die Eingaben erhalten.
3. Oben **Speichern + Neustart** wählen. Übertragen werden gemeinsam alle Einstellungen für das angeschlossene Gerät, einschließlich der Änderungen aus anderen Tabs. Bei Sprechstellen werden die ausschließlich für die Zentrale vorgesehenen Einstellungen ausgelassen.
4. Nach dem Neustart erneut **Verbinden / Lesen** anklicken und die gespeicherten Werte beziehungsweise den Status prüfen.

Leere Geheimnisfelder werden vom Tool weiterhin nicht mitgesendet; gespeicherte Kennwörter, Verbundschlüssel und Tokens bleiben erhalten. Die gemeinsame Schaltfläche verwendet denselben Speicherablauf wie bisher. Sie verbindet sich nicht automatisch mit einem anderen Gerät.

## Installation und Versionen

Paket vollständig in einen neuen Ordner entpacken, die bisherige Windows-Anwendung schließen und `ELENA-Konfiguration/ELENA-Konfiguration.exe` aus dem neuen Paket starten. `_internal` gehört zum Programm und muss mitkopiert werden.

| Baugruppe | Stand |
|---|---|
| Windows-Konfiguration | V0.11.5 |
| Zentralen-Firmware | V0.11.5 |
| Fahrkorb-/Maschinenraum-Firmware | V0.11.4, unverändert |

Die neue Speicherleiste ist eine Windows-Änderung und funktioniert auch mit einer bereits auslesbaren älteren Firmware. Die folgende Anzeigeänderung erfordert dagegen die neue Zentralen-Firmware. Diese im Tool mit Rolle **zentrale** auf den ausgewählten COM-Port flashen. Das normale Flashen erhält den Konfigurations- und Telemetriepufferbereich; kein vollständiges Löschen durchführen.

## Anzeige bei Simulator und Telemetrie

Der Telemetriepuffer schreibt regelmäßig in den internen Flash. Bei der bisherigen SDK-Konfiguration konnte dabei der Zugriff auf den externen Bildspeicher unterbrochen werden. ESPressif beschreibt diese Einschränkung für RGB-Anzeigen mit PSRAM und DMA-Zwischenpuffern in der [RGB-Treiberdokumentation](https://docs.espressif.com/projects/esp-idf/en/v5.4.4/esp32s3/api-reference/peripherals/lcd/rgb_lcd.html).

V0.11.5 baut die SDK-Bibliotheken der Zentrale mit PSRAM-XIP und einem im internen RAM ausführbaren RGB-Interruptpfad neu. TLS-Speicher wird im externen RAM reserviert, um internen Speicher für Treiber und DMA freizuhalten. Der vollständige Zeichenpuffer und die beiden internen DMA-Zwischenpuffer bleiben erhalten. Simulator, Telemetrie und Displayaktualisierung bleiben aktiv.

Die HTTPS-Telemetrie arbeitet auf dem zweiten Prozessorkern. Dadurch konkurrieren ihr Verbindungsaufbau, WLAN, Sprachtunnel und Bildausgabe nicht mehr sämtlich auf Kern 0. Die Telemetrieschleife gibt zusätzlich in jedem Durchlauf Rechenzeit frei, auch bei ständig gefüllter Messwertwarteschlange. Der vorhandene Watchdog bleibt eingeschaltet. Bei einem Task-Watchdog-Neustart hält `last_task_watchdog` die zum Timeout laufenden Tasknamen im RTC-RAM fest; sie sind Diagnosehinweise und kein alleiniger Nachweis des Verursachers.

Unter **Status lesen → display** melden `psram_xip`, `rgb_isr_iram_safe` und `tls_external_alloc` den tatsächlich einkompilierten Stand. `frozen` muss im normalen Betrieb `false` sein; `frames` und `uptime_ms` müssen fortlaufend steigen. `reset_reason` beschreibt die Ursache des letzten Starts, nicht die Anzahl aktueller Neustarts.

Für eine Prüfung Simulator und Telemetrie mit der vorhandenen Konfiguration laufen lassen und mehrere Erfassungsintervalle beobachten. Eine ruhige Anzeige muss am physischen Display bestätigt werden. Erfolgreicher WLAN-Aufbau oder steigende Bildzähler allein beweisen das nicht. Die Berichte im Paket unterscheiden Software-, Layout- und Geräteprüfung. Ein HTTP-/Zugangsfehler der Telemetrie ist gesondert vom Bildaufbau zu behandeln.

`Pruefungen/Hardware_Display.json` ist die abschließende Geräteprüfung. `Hardware_Display_Vor_Lastverteilung.json` dokumentiert den Vergleich vor der Korrektur des Watchdog-Neustarts. Der abschließende Lasttest umfasst gut zwei Minuten mit Simulator, aktivierter Anzeige und Telemetrie. Die sichtbare Flackerfreiheit wurde zusätzlich am angeschlossenen Display bestätigt.

## Entwicklung

`tools/build_central_display15.py` baut die Zentrale lokal mit dem in `firmware/platformio.ini` hinterlegten `custom_sdkconfig`. Das sind Änderungen der SDK-Bibliotheken; zusätzliche `-D`-Schalter allein reichen nicht. Der verwendete PlatformIO-Core ist vom bisherigen V0.11-Core getrennt. Die Quelltextprüfung bricht den Zentralen-Build ab, wenn PSRAM-XIP oder der sichere RGB-Interruptpfad fehlen.

Der getestete Windows-Build verwendet PlatformIO 6.2.1 / SCons 4.11.1. Das Skript gleicht beide SCons-Versionsangaben der isolierten Plattform an und übergibt die Argumente des Linkerskript-Generators über eine JSON-Datei an einen Python-Aufruf. Damit wird die Befehlszeilenbegrenzung von `cmd.exe` umgangen. `central_sdk.dependencies.lock` hält den aufgelösten SDK-Komponentenstand fest.
