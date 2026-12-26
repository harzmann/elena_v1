# Pi107g: Mini ueber Buero-WLAN, Pi weiter ueber LAN

Copyright (c) 2026 Joerg Harzmann.

Status: Vollstaendig ausgefuehrt; verbleibende Sprachverluste. [Ergebnis und Grenzen](PI107G_WLAN_COMPARISON.md).

Vom Nutzer bestaetigter Weg: gleicher Ersatz-Mini -> Buero-WLAN -> Buero-AP/LAN -> unveraenderter Pi107 -> LAN/Internet -> Hetzner-Pilotzentrale. Pi-WLAN/Service-AP aus. Der W5500 bleibt angeschlossen, wird nicht initialisiert und wird ueber RESET inaktiv gehalten. Kein Ethernet-/SPI-Takt im Mini-Sprachweg; die W5500-spezifische SDK-Zeitlimitkorrektur ist fuer den WLAN-Treiber nicht anwendbar.

Separates Ziel fahrkorb_s3_wlan_compare110/0.13.6-wlan-compare110, eigene NVS-Domaene. Audio-Quelltask, Medienkontext, Codec-/Sendelogik und Wiedergabe-/Timingfunktionen entsprechen textidentisch Pi107f. PCMA64/Protokoll4/Vollduplex, Reserven21/17/22 und Quellprioritaet5 unveraendert. Kein echtes Audio/AEC am Mini. WLAN b/g/n2,4GHz ohne Energiesparmodus, automatische Auswahl des staerksten passenden Buero-AP wie Pi107c. AP-BSSID/Kanal/RSSI und Speicherzustand werden gemessen; Funk-/Internetlast ist zwischen den getrennten Laeufen nicht identisch garantiert.

Geplant: stabile60s-Verbindung als Pflichtvortest; bei instabilem Mini stoppen. Danach30sVorlauf, P100,24x300s=7200s/360000Referenzframes, P100,540sEinzelruf, echte Pi-OS-/Mini-Neustarts im Leerlauf, P100,300sNachlauf und abschliessenderP100. Keine W5500-SEND_OK-Testpause im WLAN-Pfad; sie war eine getrennte Treiberregression im Ethernet-Lauf.

Diagnose:64Bit-WLAN-Ereignisse mit Original-SDK-Trennungsgrund, Status, vorherigemRSSI/Kanal und Transport-Bootkennung, unabhaengige First-Fault-Latches, explizite Bereitschaftswechsel/Transportoeffnungen und manuelle Reconnect-Anforderungen. EndPacket-Sendefehler mit errno/Stufe/Zeitpunkt/internerSpeicherreserve sowie Sender-Sequenzaudit. Quell-/Wiedergabe-/PLC-/RTP-Zaehler und Header-Mitschnitte anPi und vorAsterisk getrennt. Nur eigene Testgespraeche; echte Notrufanforderungen haben Vorrang. Authentifizierung und Sequenzpruefungen unveraendert.

Vergleich: hauptsaechlich Pi107f (gleiches aktuelles Audioverhalten, Ethernet) und Pi107c (frueherer Mini-WLAN-Lauf). UDP-Paketverluste werden nicht mit fehlenden Audio-Erzeugungstakten oder verspaeteten Audioframes gleichgesetzt. Vollstaendige Originalsicherung, Herkunfts-/Artefaktpruefung und Ruecklesen der geflashtenBINs vor Test; danach Original-Mini vollstaendig4MiB/alle3BINs sowie112Pi-Dateien und Konfiguration pruefen, eigene Beobachter/Gegenstelle beenden.
