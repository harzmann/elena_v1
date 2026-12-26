# Freigegebene Mini-Beta: Pi107f Ethernet

Copyright (c) 2026 Joerg Harzmann.

**Freigabe:** Pi107f Ethernet als Mini-Beta, Version 0.13.5-w5500-fix109, Build 831b5282a90042ccdf6b3b8304cd3b0074b9add1e848490221c73a79df33e4ee.
[Getestetes Paket](Pi107f_Ethernet_Beta.zip) · [Qualifikation](Pi107f_Qualifikation.json) · [Pruefbericht](../../docs/PI107F_W5500_FIX_QUALIFICATION.md).

Das ZIP enthaelt die unveraenderten drei fertigen BINs, die oeffentlichen kanonischen Quellen des offiziellen Buildstands, Lizenzen und Pruefzusammenfassung. Quelle und BINs stimmen mit dem getesteten Stand ueberein. Es wurden weder neue Firmware gebaut noch vollstaendige Geraete-/NVS-Sicherungen oder Betriebszugangsdaten in das Paket aufgenommen. Die Pruefung wurde an den drei BINs aus dem fertigen Transfer-ZIP wiederholt.

## Erforderliche Einrichtung

- Board: ESP32-S3FH4R2 Mini, 4 MiB Flash / 2 MiB PSRAM; W5500/USR-ES1.
- Verdrahtung: SCK GPIO4, MOSI5, MISO6, CS7, RESET8; INT unbeschaltet.
- Flashadressen: bootloader.bin 0x0, partitions.bin 0x8000, firmware.bin 0x10000.
- **Vor Betriebsfreigabe SPI 4 MHz setzen und im Status bestaetigen.** Der unveraenderte Testbuild speichert den SPI-Takt in NVS und startet ohne vorhandene Einstellung mit 1 MHz. Vor dem Einspielen einer gueltigen Stationskonfiguration im Leerlauf per USB `{"id":1,"cmd":"bench_spi","mhz":4}` senden; nach dem Neustart `ethernet.spi_mhz=4` bestaetigen.
- Danach eigene Stations-/Netzkonfiguration mit dem vorhandenen USB-Werkzeug provisionieren. Das aktuelle Schema verlangt auch nichtleere WLAN-Felder, obwohl WLAN in dieser Firmware aus bleibt; vorhandene Installationskonfiguration verwenden. Keine Zugangsdaten sind im Paket enthalten.
- Betriebsparameter: Ethernet, WLAN aus, PCMA64 / Protokoll 4 / Vollduplex, Reserven 21/17/22 und Quellprioritaet 5.

## Nachweis und Grenze

7200 s / 360000 Referenzframes, 540 s Einzelruf, echte Pi-/Mini-Neustarts und 300 s Nachlauf ohne erfasste Sendefehler, Audiofehlframes oder RTP-Verluste. Vier P100-Kontrollrufe im ersten Versuch. Die kontrollierte SDK-Zeitlimitregression und neun Abschlusslogiktests sind dokumentiert. Dies ist die freigegebene **synthetisch gepruefte Mini-Ethernet-Beta**; kein nachtraeglich behaupteter akustischer/AEC- oder SPE-/Seriennachweis.

Alle anderen Firmwarestaende sind [archivierte Testversionen](../archive/firmware_tests/README.md). Die Firmwareentwicklung pausiert bis ein SPE-Versuchstraeger fuer Zentrale und Fahrkorb verfuegbar ist.
