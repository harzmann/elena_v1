# Eigenes Laborprofil elena-reference-1, Revision 1

Copyright © 2026 Jörg Harzmann.

Dieses Profil gehört ausschließlich zum ELENA-Labor. Es beschreibt keine
kommerzielle Steuerung. Eine reale Quelle benötigt eine eigene geprüfte Zuordnung.
Alle Adressen sind dezimal, Modbus-Adressen sind nullbasiert. Mehrwortregister
verwenden das höherwertige Wort zuerst. BACnet-Objekte sind Analog Value (Typ 2),
Present Value (Property 85); deren Real-Werte sind bereits auf technische Einheiten
skaliert. CAN-Werte sind little endian. Die CAN-Objektbelegung ist der hier
implementierte lesbare Ausschnitt; daraus folgt keine vollständige Profilkonformität.

| Datenpunkt | Modbus FC4 Register | Typ | Modbus/CAN Faktor | BACnet Instanz | CAN Index / Subindex |
|---|---:|---|---:|---:|---|
| state_id | 0 | u16 | 1 | 0 | 0x2100 / 0 |
| floor | 1 | i16 | 1 | 1 | 0x2101 / 0 |
| target | 2 | i16 | 1 | 2 | 0x2102 / 0 |
| position_mm | 3 | i32 | 1 | 3 | 0x6383 / 1 |
| speed_mm_s | 5 | i32 | 1 | 4 | 0x6433 / 0 |
| door_pct | 7 | u16 | 0.1 | 5 | 0x2105 / 0 |
| load_pct | 8 | u16 | 0.1 | 6 | 0x6480 / 1 |
| trips | 9 | u32 | 1 | 7 | 0x2107 / 0 |
| fault | 11 | u16 | 1 | 8 | 0x2108 / 0 |
| direction | 12 | i16 | 1 | 9 | 0x2109 / 0 |
| moving | 13 | u16 | 1 | 10 | 0x210A / 0 |
| up | 14 | u16 | 1 | 11 | 0x210B / 0 |
| down | 15 | u16 | 1 | 12 | 0x210C / 0 |
| car | 16 | u16 | 1 | 13 | 0x210D / 0 |
| running | 17 | u16 | 1 | 14 | 0x210E / 0 |
| paused | 18 | u16 | 1 | 15 | 0x210F / 0 |
| epoch | 19 | u32 | 1 | 16 | 0x2110 / 0 |
| door_state | 21 | u16 | 1 | 17 | 0x2111 / 0 |

## Technische Werte und Zustände

Position in mm, Geschwindigkeit mit Vorzeichen in mm/s, Türöffnung und Last in
Prozent. moving bezeichnet Bewegung unabhängig von einer numerischen Geschwindigkeit.
Richtung: -1 abwärts, 0 keine Richtung, 1 aufwärts. Die fünf Etagen verwenden 0–4.
up/down/car sind Bitmasken: Bit 0 ist EG. Mehrere Rufe an einer Etage werden getrennt
gehalten. epoch trennt Zählerstände verschiedener Simulationsläufe. trips zählt Fahrten.

door_state: 0 geschlossen, 1 öffnend, 2 offen, 3 schließend, 4 blockiert,
5 Türfehler, 6 unbekannt. state_id: 0 START, 1 BEREIT, 2 TUER ZU,
3 VERRIEGELN, 4 ANFAHREN, 5 FAHRT, 6 BREMSEN, 7 BUENDIG, 8 TUER AUF,
9 OFFEN, 10 LICHTSCHRANKE, 11 UEBERLAST, 12 NOTHALT, 13 NETZAUSFALL,
14 BEFREIUNG, 15 BRANDFAHRT, 16 INSPEKTION, 17 WARTUNG, 18 TUERFEHLER,
19 SICHERHEIT. running/paused sind zusätzliche Laborindikatoren.

Der BACnet-Emulator unterstützt Who-Is/I-Am, ReadProperty,
ReadPropertyMultiple und unbestätigte COV-Abonnements für seine Referenzobjekte.
Der Adapter nutzt ReadPropertyMultiple mit Rückfall auf einzelne ReadProperty-
Abfragen. COV-Empfang wird vom Adapter derzeit nicht zur Erfassung verwendet.
Die Anlagenidentität und Eigenschaften echter Lift-Objekte können über konfigurierte
Objekttypen, Instanzen, Properties und numerische Array-Indizes gelesen werden.
Komplexe Strukturen, Zeichenkettenwerte, BBMD und segmentierte Antworten fehlen.

CAN: SDO-Upload auf 0x600 + Node, Antwort auf 0x580 + Node; nur beschleunigte
16-/32-bit-Zugriffe. Boot-up und zyklischer Heartbeat auf 0x700 + Node;
EMCY auf 0x80 + Node bei Fehlerwechsel. Der Emulator sendet zusätzlich alle 100 ms
PDO 0x18C mit Position u32, absoluter Geschwindigkeit u16 und einem reservierten
Byte. Die Anwendung wertet Heartbeat/EMCY derzeit nicht als eigenständige
V2-Ereignisse aus; Fehler werden über konfigurierte Datenpunkte gelesen.

## Eigene Zuordnungen

Die JSON-Zuordnung benennt interne Datenpunkte und enthält nur deklarative Optionen.
Beispiel für einen eigenen Modbus-Messpunkt:

```json
{"position_mm":{"address":100,"function":4,"type":"i32","scale":1}}
```

Beispiel eines eigenen BACnet-Messpunkts:

```json
{"floor":{"object_type":2,"instance":42,"property":85}}
```

Beispiel für Empfang des eigenen Positions-PDO:

```json
{"position_mm":{"pdo_id":396,"byte":0,"type":"u32","little_endian":true}}
```

SDO-Zuordnungen benötigen index und optional subindex. Unterstützte Skalardatentypen:
u16, i16, u32, i32, f32. scale und offset rechnen in die oben genannten Einheiten um;
invalid bezeichnet einen ungültigen Quellwert. enum ordnet numerische Quellzustände
explizit zu; mask blendet nicht relevante Bits aus. word_swap vertauscht Modbus-
Wörter. Nicht aufgeführte Punkte bleiben unbekannt. Die Etagentabelle übersetzt auch
negative Quellcodes in nichtnegative ELENA-Indizes, z.B. {"-1":0,"0":1,"1":2}.
Rufmasken des Referenzprofils unterstützen maximal 16 Bits; die V2-Ruflisten sind
bereits auf bis zu 256 Einträge ausgelegt. Mehrere Türen und komplexe Betriebsarten
sind im V2-Servermodell vorgesehen; die Referenzadapter liefern derzeit Tür A.

Für reale Quellen muss ein explizites Profil mit freigegebenen lesbaren Punkten,
Etagen und Einheiten vorliegen. Eine eigene Profilkennung und Revision machen die
Zuordnung nachvollziehbar. Abfrageintervall und Veraltet-Schwelle werden zusammen
mit der tatsächlich erreichbaren Buszykluszeit geprüft. Auflösung und Zählerepoche
sind Eigenschaften der Datenquelle; fehlende Rücksetzkennungen müssen beim realen
Anlagenwechsel betrieblich berücksichtigt werden.
