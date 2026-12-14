# ELENA V0.11.1: Bootloader und gepufferte Anzeige

## Nachgewiesene Startursache

Die Zentrale wurde korrekt mit einem ESP32-S3-Bootloader, einer Partitionstabelle und der Anwendung beliefert. Das bisherige Windows-Flashprogramm übergab jedoch `--flash_mode qio`. Esptool änderte deshalb den ursprünglich korrekten ROM-Bootheader von DIO auf QIO und berechnete dessen SHA256 neu. Eine erfolgreiche Schreibprüfung konnte diesen semantischen Fehler nicht erkennen.

Auf der angeschlossenen Waveshare ESP32-S3-Touch-LCD-4.3B wurde eine Neustartschleife erfasst:

```text
rst:0x7 (TG0WDT_SYS_RST),boot:0x8 (SPI_FAST_FLASH_BOOT)
mode:QIO, clock div:1
load:0x3fce2820,len:0x10cc
ets_loader.c 78
```

Der zurückgelesene Bootloader entsprach bytegenau dem durch Esptool mit QIO veränderten Original. Originalheader: `e9 03 02 4f`; fehlerhafter Flashheader: `e9 03 00 4f`. Die Fehlerstelle liegt vor dem Start der Arduino-Anwendung; WLAN, Gerätezugang, LCD-Konfiguration und eine fehlende RTC-Uhrzeit waren nicht die Ursache.

## Korrektur

Das Windows-Tool V0.11.1 verwendet DIO für den ROM-Bootheader. Der zweite Bootloader initialisiert weiterhin den vorgesehenen QIO-Laufzeitbetrieb; OPI-PSRAM und die Speicherbestückung bleiben passend zu den Geräten erhalten. Zentrale: 16 MB Flash; beide Sprechstellen: 8 MB Flash; alle mit 8 MB OPI-PSRAM.

Es werden weiterhin nur Bootloader ab `0x0`, Partitionstabelle ab `0x8000` und Anwendung ab `0x10000` geschrieben. Der NVS-Bereich und der ELENA-Sendepuffer werden nicht vollständig gelöscht. Zum erneuten Flashen ausschließlich das korrigierte Tool V0.11.1 verwenden. Ältere EXE-Dateien können den Fehler beim erneuten Flashen wieder erzeugen.

Die zentrale RGB-Anzeige zeichnet zusätzlich in einen separaten PSRAM-Bildspeicher. Erst das fertig gezeichnete Bild wird an den Display-Bildspeicher übergeben. So wird das Löschen und schrittweise Neuzeichnen der gesamten Oberfläche nicht mehr direkt angezeigt. Zwei zusätzliche DMA-Zwischenpuffer im internen RAM halten jeweils zehn Bildschirmzeilen und entkoppeln die laufende RGB-Ausgabe von kurzen Zugriffsspitzen auf den PSRAM. Das ist eine gepufferte Darstellung, keine Zusicherung einer hardwareseitig synchronisierten, vollständig tearingfreien Bildumschaltung.

Die Anzeige wurde auf dem Versuchsträger getrennt untersucht: Abschalten der Eingangsabfrage änderte das verbleibende Flackern nicht. Anhalten ausschließlich des Neuzeichnens ergab dagegen ein ruhiges Standbild bei weiter laufender Firmware. Deshalb wurde zusätzlich zur Zeichenfläche der RGB-DMA-Datenpfad gepuffert. Hintergrund zur verwendeten Betriebsart: [Espressif: Bounce Buffer with Single PSRAM Frame Buffer](https://docs.espressif.com/projects/esp-idf/en/v5.5.2/esp32s3/api-reference/peripherals/lcd/rgb_lcd.html#bounce-buffer-with-single-psram-frame-buffer).

Für lokale Eingrenzung steht auf der Zentrale der USB-Diagnosebefehl `display_diagnostic` mit den optionalen booleschen Feldern `freeze` und `input_polling` bereit. Er ist während aktiver Gespräche gesperrt. Die Schalter werden nicht gespeichert; nach Neustart sind Bildaufbau und Eingangsabfrage wieder aktiv. Der USB-Status meldet unter `display` Bildzähler, Zeichenpuffer, Diagnosezustand und Anzahl der DMA-Zwischenpufferzeilen. Ein eingefrorenes Diagnosebild ersetzt keine laufende Statusanzeige.

## Bedienung

Das neue ZIP vollständig in einen separaten Ordner entpacken. `ELENA-Konfiguration/ELENA-Konfiguration.exe` mit dem zugehörigen Ordner `_internal` verwenden. Zum Übernehmen der gepufferten Anzeige muss auch die neue Zentralen-Firmware V0.11.1 geflasht werden. Das USB-Tool zeigt V0.11.1 im Fenstertitel; `Verbinden / Lesen` meldet die tatsächlich auf dem Gerät vorhandene Firmwareversion.

Beim Start in den Downloadmodus gegebenenfalls BOOT halten und USB neu verbinden. Nach erfolgreichem Flashen normal ohne BOOT neu starten, Ports aktualisieren und verbinden. Bleibt ein manuell gestarteter Downloadmodus aktiv, RESET drücken oder alle Versorgungen kurz trennen. Dieses Verhalten ist von der hier behobenen QIO-Neustartschleife zu unterscheiden.

## Nachweise und Grenzen

- Ein Regressionstest verwendet die echte Esptool-Imagebearbeitung für alle drei Rollen. Er reproduziert die QIO-Veränderung und prüft, dass der korrigierte Flashaufruf den DIO-Bootloader erhält.
- Die kompilierte Windows-EXE wird zusätzlich auf den tatsächlich enthaltenen DIO-Flashcode geprüft. GUI und lokaler Simulatorstart werden getestet.
- Die angeschlossene Zentrale wurde nach Reparatur über USB erkannt. Display, Touch und SD meldeten erfolgreiche Initialisierung; 8 MB PSRAM waren verfügbar. Ein Software-Neustart und anschließend sieben Statusmessungen über 30 Sekunden bestätigten kontinuierlich steigende Laufzeit. Der Benutzer bestätigte die sichtbare Oberfläche.
- Weitere Nachweise zur aktualisierten V0.11.1-Firmware und zur gepufferten Anzeige befinden sich im mitgelieferten Ordner `Pruefungen`. Der physische Bildvergleich wird getrennt von USB- und Laufzeitmessungen bewertet.
- Sprachweg, Akustik, WLAN-/ELENA-Verbindung und Langzeitbetrieb sind durch diese Startfehlerprüfung nicht erneut abgenommen.

Technischer Hintergrund: [Esptool-Imageformat](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/firmware-image-format.html), [vergleichbarer S3-QIO-Bootfehler](https://github.com/esp-rs/espflash/issues/657).
