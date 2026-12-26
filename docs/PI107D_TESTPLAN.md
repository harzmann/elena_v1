# Pi107d: Mini mit W5500 - laufender Pruefauftrag

Copyright (c) 2026 Joerg Harzmann.

24.12.2026. **Vorbereitung und Ethernet-Stabilitaetspruefung bestanden; Sprachpruefung gestartet. Noch kein abgeschlossenes Dauerlaufergebnis.**

Aufbau: Ersatz-Mini ESP32-S3FH4R2 -> W5500 USR-ES1 -> LAN -> Pi107 -> LAN/Internet -> Hetzner-Pilotzentrale. WLAN am Mini und Pi aus; Service-AP aus. Pi-Anwendung unveraendert Pi3-Central-0.2.1-timeline107. Lokale und externe Sprache PCMA64, Vollduplex, Protokoll4, Pufferreserven21/17/22Frames wie Pi107c.

W5500 laut Steckplan_A_Mini_Ein_Breadboard.pdf: SCK4, MOSI5, MISO6, CS7, Reset8, INT offen. Native ESP-IDF-Ethernet/lwIP-Anbindung, Polling, SPI1MHz zum Ersttest; Link100Mbit/s Vollduplex bestaetigt. Firmware0.13.2-synthetic107d, Build27e1c29870ee2c46d09c7818c600f055bdfa72bd1d1551ef0498cea383ccfff8. Alle drei BINs gegen eingefrorenen Quellstand und nach Flashen durch Ruecklesen geprueft. Frische vollstaendige4MiB-Sicherung dieses Minis erstellt; Original-Auslieferungs-BINs ebenfalls zugeordnet. Nur NVS-Sektoren unterschieden sich gegen die fruehere Pi107c-Sicherung; der neue komplette Zustand wird fuer die Ruecksicherung verwendet.

Ablauf:60s Ethernet-Stabilitaet,30s Sprach-Vorlauf, P100,24x300s=7200s Referenzsprache, P100,540s Einzelruf, echter Pi-OS- und Mini-Neustart, P100,300s Nachlauf, P100. Lokale Header am Pi und RTP vor Asterisk werden separat erfasst. Keine kuenstlichen Netzwerkverzoegerungen in diesem direkten Basisvergleich.

Mini: synthetischer Generator und Software-Wiedergabe, keine Audiohardware, kein I2S und keine echte AEC. RTC, SD und OLED werden nicht angesteuert. Vorhandene Pi107b-Waveshare-Messwerte und Pi107c-Mini-WLAN-Messwerte bleiben erhalten. Akustische Wiedergabeluecken sind mit diesem Aufbau nicht unmittelbar messbar.

Notruf/Sprachprioritaet: keine fremden Gespraeche beenden; ausschliesslich eigene Testkennungen. Neustarts und Konfigurationswechsel nur im geprueften Leerlauf. Bei Verbindungsabbruch oder unerwartetem Neustart wird der Lauf als fehlgeschlagen dokumentiert. Nach Abschluss Original-Mini ruecksichern/ruecklesen, Pi-Konfiguration wiederherstellen und eigene Beobachter/Gegenstelle beenden. Waveshare ist aktuell nicht angeschlossen; ein normaler akustischer Abschluss-/Waveshare-Test ist damit nicht moeglich.

Messwerte: [Ablauf](../tmp/service_web23/pi107d/campaign.json), [Geraetezustand](../tmp/service_web23/pi107d/hardware-result.json). Zwischenwerte eines laufenden Fensters stehen zunaechst nur lokal im Beobachter; kein fehlendes Endergebnis als Nullverlust bewerten. Der Abschlussbericht wird nach erfolgreicher Pruefung unter PI107D_ETHERNET_COMPARISON.md erzeugt.
