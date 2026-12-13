# Notruf V03 - elektrische Pin-Typen und ERC

© 2026 Jörg Harzmann

Vier bearbeitbare Einblatt-Schaltplaene mit projektlokalen Symbolbibliotheken und nativen KiCad-PDF-Exporten. Gesamt-PDF: vier Seiten. KiCad CLI 9.0.2.

## Ergebnis

Alle vier gelieferten Schaltplaene: 0 ERC-Fehler, 0 ERC-Warnungen, 0 Ausschluesse. Alle Standardregeln bleiben aktiv. Das Verbindungsraster ist passend zur bestehenden Zeichnung auf 1,0 mm eingestellt. Die erste Pin-Typ-Pruefung und die abschliessenden nativen JSON-/Textberichte liegen unter ERC/.

633 Bauteile und 2155 physische Pins. Jede elektrische Netz-Pinmenge wurde gegen das korrigierte Schaltungsmodell verglichen, einschliesslich aller gestapelten Pins und beabsichtigten NC-Anschluesse. Die nativen XML-Pin-Typen und eingebetteten/lokalen Bibliotheksdefinitionen stimmen ueberein. Pin_Typen_V03.csv und Pinabgleich_V03.csv enthalten die vollstaendige Zuordnung mit Datenblattquellen.

## Konkrete Aenderungen

- Zentrale U20 / DS3231SN: Pins 5...12 gemaess Datenblatt an GND. Die vorherige NC-Kennzeichnung war falsch.
- Sprechstelle U20 / ADIN1110: TEST1, Pin 26, erhaelt den vorgeschriebenen 1,5-kOhm-Pull-up R205 nach VDDIO / +3V3. TEST2 bleibt unbeschaltet.
- Zentrale U40 / LTC4296: SDO Pin 10 und Pull-up R350 liegen jetzt auf PSE_MISO_RAW. Neuer U41 / SN74LVC1G125 puffert diesen Rueckkanal auf SPI_MISO; /OE wird durch PSE_CS_N gesteuert. C450 = 100 nF ist die lokale Abblockung. Der Open-Drain-Ausgang wird damit physisch vom gemeinsamen Tri-State-Bus entkoppelt, ohne seinen korrekten ERC-Typ umzudeklarieren.
- I/O J1 Pin 11: im bisherigen Entwurf nur als unbenutztes IO_RST_H_N-Einzelnetz vorhanden, ohne Verbindung ueber den Isolator. Jetzt explizit NC / Reserve. Der Feldreset IO_RST_N entsteht weiterhin lokal durch U4 aus POR_RC. Es wurde keine bisher vorhandene Host-Reset-Funktion entfernt.
- Offene, unbelastete Leitungsenden wurden entfernt. Echte Einspeisepunkte und Versorgungen hinter passiven Filtern, Schutzdioden, Sicherungen oder Schaltstufen besitzen dokumentierte PWR_FLAG-Symbole. Diese markieren Versorgungsquellen fuer ERC; sie ueberbruecken keine Bauteile und erzeugen keine physische Spannungsquelle.
- Gestapelte Versorgungspins bleiben elektrisch explizit angeschlossen. Nur ihre doppelten Texte sind verborgen; versteckte power_in-Pins erzeugen dadurch keine ungewollten globalen Aliasnamen mehr.

## Elektrische Modellierung und Firmwarebedingungen

Digitale Ein-/Ausgaenge, bidirektionale GPIOs, Tri-State-SPI-Ausgaenge, Open-Drain-Ausgaenge sowie power_in/power_out sind nach Funktion getrennt. Nur echte NC/DNC-Pins verwenden no_connect. Analoge Referenz-/Bootstrap-/RC-Anschluesse und passive Strompfade werden passend als passive modelliert; kein pauschales Passivsetzen aktiver ICs.

Die zusammengeschalteten MCP23017/MCP23S17-Interruptausgaenge erfordern IOCON.ODR=1 vor dem Aktivieren der Interrupts. Alle SPI-Chip-Selects muessen gegenseitig verriegelt sein; PSE-Zugriffe beachten die LTC4296-Timinggrenzen. SIM7600 liefert PCM_CLK und PCM_SYNC; der ESP32 wird hierfuer als PCM/I2S-Slave betrieben. Die AXC-DIR-Beschaltung bleibt erhalten.

## Entwurfsgrenzen

ERC prueft die elektrischen Verbindungsregeln des Schemas und ersetzt keine Fertigungs- oder Systemfreigabe. Footprints, konkrete Magnetics-Padzuordnung, Strom-/Spannungs-/Schutzdimensionierung, Leiterplattenlayout und praktische Funktions-, Audio-, EMV- und Notrufpruefungen sind weiterhin offen. Ausgangsstrom bisher vorlaeufig 0,5 A je Kanal. Die Normen- und Serienqualifikation ist kein Bestandteil dieses ERC-Schrittes.

## Verwendung

Je Baugruppe KiCad/<Z|S|I|M>/<Kennung>_Stromlauf_V03.kicad_pro oeffnen. NotrufV03.kicad_sym und sym-lib-table liegen daneben und gehoeren zum Projekt. Die Bibliotheken verwenden KIPRJMOD; es ist keine zentrale Bibliotheksinstallation erforderlich.

PDF/ enthaelt die vier Einzelblaetter. Netzlisten/ enthaelt native XML-Exporte. ERC/ enthaelt native Abschlussberichte und die erste Pruefung nach Pin-Typ-Zuweisung. CSV/JSON-Dateien dokumentieren alle Pin-Typen, Einspeisepunkte und Schaltungsaenderungen. Generatoren im Ursprungsprojekt: tools/build_stromlauf_v02.py und tools/qualify_erc_v03.py. Die Regeneration benoetigt die V01-Projektquellen und das lokale KiCad-Docker-Image.

## Blattgroessen

- Z: A0, ein Blatt.
- S: A0, ein Blatt.
- I: A0, ein Blatt.
- M: A1, ein Blatt.
