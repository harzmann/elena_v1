# Interner Speicher der ESP32-S3-Zentrale – Zwischenstand

Aktueller abgeschlossener Bericht: [SRAM78.md](SRAM78.md).

Stand: 19.12.2026. **Die Speichermessung ist noch nicht abgeschlossen.** Der zusätzliche Diagnosebuild 0.11.33 zeigte beim Start ohne Web/Service-AP eine Watchdog-Neustartschleife. Deshalb wurden weitere Profile und Sprachversuche gestoppt und die Rückkehr zum vorher geprüften Stand 0.11.32 eingeleitet. Dieser Bericht ist keine Freigabe des Diagnosebuilds und kein Nachweis zur Behebung der bisherigen Sprachlücken.

## Vorhandener Speicher

Der ESP32-S3 besitzt **512 KB internen SRAM und zusätzlich 16 KB RTC-SRAM**. Auf der verwendeten Waveshare-Platine sind außerdem **8 MB PSRAM und 16 MB Flash** vorhanden. PSRAM ersetzt internen SRAM für Treiber, bestimmte DMA-Puffer und andere intern zu reservierende Daten nicht vollständig. Die 512 KB stehen nicht vollständig als dynamischer Anwendungsspeicher zur Verfügung: unter anderem benötigen intern ausgeführter Code, statische Daten und das Betriebssystem Platz.

In diesem Diagnosebuild meldet der interne, byteweise nutzbare Heap insgesamt **280.144 Byte**. Das ist seine Kapazität, nicht der freie Rest. Der fertige Build enthält zusätzlich 112.656 Byte statische DRAM-Sektionen einschließlich `.noinit`; diese sind keine weiteren freien Heap-Bytes. Der Diagnosebuild benötigt selbst zusätzlichen Speicher. Seine freien Werte dürfen deshalb nicht ohne Weiteres auf den normalen Stand 0.11.32 übertragen werden; dessen zuvor gemessener Leerlaufrest lag bei ungefähr 32 KB.

[Espressif ESP32-S3](https://www.espressif.com/en/chip/esp32-s3-en). Ein ESP32-P4 besitzt nominell **768 KB SRAM** im HP-System, benötigt für WLAN jedoch einen separaten Funkbaustein. Er ist kein austauschbarer S3 mit größerem Speicher. [Espressif ESP32-P4](https://www.espressif.com/en/products/socs/esp32-p4).

## Tatsächlich abgeschlossene Leerlaufmessungen

Gleicher Diagnosebuild, Büro-WLAN, BSSID und RSSI gleich, Service-AP aktiv. Kein Gespräch aktiv. Je Profil acht Statusmessungen über 24 Sekunden; Tabelle: anschließende Heap-Momentaufnahme. Display aus bedeutet keine Display-Initialisierung ab Neustart; I/O-, RTC- und SD-Dienste bleiben erhalten. Die Notruffunktion wird nicht deaktiviert.

| Profil | Intern frei | Größter interner Block | Intern DMA-fähig frei | PSRAM frei |
|---|---:|---:|---:|---:|
| Vollständig | 24.976 B | 12.780 B | 17.216 B | 4.841.628 B |
| Display nicht initialisiert | 59.420 B | 31.724 B | 51.660 B | 6.378.920 B |
| Entlastung durch Display-Verzicht | **34.444 B** | **18.944 B** | **34.444 B** | **1.537.292 B** |

Beide abgeschlossenen Profile hatten null aufgezeichnete fehlgeschlagene Reservierungen während dieser Leerlaufmessung. Das sagt nichts über Fehlerfreiheit unter Sprachlast aus. Für Web/AP aus, vollständig headless und die geplante abschließende Wiederholung liegen keine abgeschlossenen Messungen vor. Auch das Abschalten nur des AP im laufenden Betrieb endete zuvor mit einer ausgebliebenen USB-Antwort; anschließend wurde das Ausgangsprofil erfolgreich wiederhergestellt.

## Heap-Verbrauch nach reservierender Aufgabe

Die SDK-Zuordnung benennt die Aufgabe, die einen noch belegten Block reserviert hat. Sie benennt nicht zwingend dessen späteren Nutzer. Insbesondere erscheinen durch eine Aufgabe angelegte Stacks anderer Aufgaben beim Ersteller. Stacks dürfen daher nicht nochmals zu diesen Zahlen addiert werden. Statische globale Daten und intern ausgeführter Code sind in dieser Tabelle nicht enthalten. Die Werte enthalten den Diagnoseeinfluss und sind Momentaufnahmen.

| Reservierende Aufgabe / Gruppe | Intern, vollständig | Intern, ohne Display |
|---|---:|---:|
| `loopTask` – Initialisierung und gemeinsam genutzte Ressourcen | 106.004 B | 105.984 B |
| `display_io` – einschließlich hier angelegter Display-Ressourcen | 41.296 B | 6.744 B |
| `wifi` | 23.452 B | 23.612 B |
| `ipc0` | 21.588 B | 21.588 B |
| `elena_https` | 15.748 B | 15.756 B |
| `sd_logger` | 6.176 B | 6.176 B |
| Boot / nicht verfolgter Ersteller | 5.096 B | 5.096 B |
| `elena_voice` | 2.788 B | 3.044 B |

Die übrigen kleineren Einträge und die derzeit keiner lebenden Aufgabe zuordenbaren Handles sind in den Rohdaten erhalten. Kein Ersteller- oder Blockpuffer wurde als voll gemeldet. Die Aufgabe `display_io` bleibt ohne Display bestehen, weil sie auch I/O und RTC bedient. Der Name allein beschreibt also nicht ihre gesamte Funktion.

Stack-Minimalreserven und Speicherart wurden ebenfalls erfasst. Der HTTP-Stack liegt im PSRAM; die übrigen erfassten Aufgabenstacks liegen intern. Die Zuordnung ihrer Basisadresse zu einzelnen SDK-Heapblöcken lieferte in dieser Diagnoseansicht keine Treffer. Deshalb werden hier keine vermeintlich gemessenen individuellen Stack-Reservierungsgrößen ausgewiesen.

## Reservierungsfehler und Diagnoseabbruch

Die neue Aufzeichnung erfasste eine absichtlich unmögliche Reservierung von 1.048.576 Byte internem, DMA-fähigem Speicher mit Aufgabe, Core und Aufrufkette. Das Verfahren verbraucht hierfür nicht erst den übrigen freien Speicher. Die Dekodierung wurde gegen genau die ELF-Datei geprüft, deren SHA-256 im tatsächlich übertragenen Firmware-BIN hinterlegt ist:

`loopTask → loop → usbTick → handleUSB → sram76::selfTest (sram_diagnostic76.h:51) → heap_caps_malloc → heap_caps_alloc_failed`.

**Das ist ausschließlich der kontrollierte Testfehler. Für die zuvor während Gesprächen beobachteten echten Reservierungsfehler liegt aus dieser abgebrochenen Messreihe noch keine belegte Aufrufstelle vor.** Insbesondere ist nicht bewiesen, dass diese unmittelbar im Sprachdecoder entstehen.

Im Profil ohne Web/AP zeigen die Watchdog-Aufrufketten während des WLAN-Starts unter anderem `WiFiGenericClass::mode → esp_wifi_start → free → heap_caps_update_per_task_info_free`; parallel läuft `timer_process_alarm → free → heap_caps_update_per_task_info_free → xQueueSemaphoreTake → vTaskPlaceOnEventList/vListInsert`. Damit ist eine Blockierung im zusätzlich aktivierten SDK-Heap-Task-Tracking sichtbar. Ein identischer Fehler des vorherigen Betriebsbuilds oder eine Erklärung seiner bisherigen Wiedergabelücken ist dadurch nicht nachgewiesen. Weitere Versuche mit dieser Instrumentierung wurden gestoppt. Es wurde kein neuer Sprach-Testendpunkt auf dem Pilotserver eingerichtet.

## Einordnung für die Serienarchitektur

Display-Verzicht bringt bereits nachweisbar etwa **33,6 KiB internen SRAM** und größere zusammenhängende Reserven. Ein Service-Modus muss die Notruffunktion dafür nicht deaktivieren. Die zusätzliche Entlastung durch Web/AP-Verzicht ist noch offen.

Ein separater UI-ESP32 könnte Display, Webserver und Service-AP übernehmen. Er erweitert nicht den adressierbaren Speicher des Hauptcontrollers, sondern übernimmt deren Ressourcenverbrauch. Für Status und Konfiguration ist eine begrenzte, entkoppelte Schnittstelle nötig; Audio gehört nicht über diesen I²C-Steuerkanal. Ein blockierter UI-Controller darf den bestehenden RTC-/I/O-Bus oder den Notrufablauf nicht blockieren. Ein eigener Bus oder eine UART-Verbindung wäre dafür zu prüfen. Aus den bisherigen zwei Profilen folgt noch keine vollständige Speicherbilanz einer solchen Auslagerung.

## Abschließende Wiederherstellung

Zentrale wieder **0.11.32**, Fahrkorb unverändert **0.11.22**. Alle drei übertragenen Firmware-Images vollständig zurückgelesen und mit den geprüften Dateien verglichen. Öffentliche Gerätekonfigurationen beider Geräte unverändert. Display und Service-AP aktiv, Büro-WLAN mit RSSI −47 dBm, Fahrkorb online, Hetzner-Sprachprofil bereit. Der abschließende Typ-3-Prüfruf wurde im ersten Versuch quittiert, serverseitig gespeichert und regulär beendet; kein Operatoralarm. Abschließende USB-Gesundheitsprüfung erfolgreich. Die zusätzlichen Sprachvergleichstests wurden wegen des Diagnosefehlers nicht gestartet.
