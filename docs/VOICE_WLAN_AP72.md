# WLAN-Dauervergleich über die tatsächliche Hetzner-Pilotzentrale

Stand: 19.12.2026. **Keine Variante ist in dieser Messung vollständig fehlerfrei. Die direkte Service-AP-Verbindung bringt keinen belegten Gesamtvorteil.**

Unveränderte Firmware: Zentrale **0.11.32**, Fahrkorb **0.11.22**. Keine Firmwareübertragung und keine Änderung von Audio-, AEC-, Puffer- oder Aufgabenprioritäten während des Vergleichs. Nach Abschluss: Betriebskonfiguration beider Geräte wiederhergestellt, Service-AP wieder aktiv, Fahrkorb online, Zentrale mit Hetzner verbunden, kein Testgespräch aktiv. Abschließender Typ-3-Prüfruf über den tatsächlichen Server im ersten Versuch quittiert und regulär beendet.

## Kompakte Gegenüberstellung

Jeder vollständige Lauf enthält dieselben **540 Sekunden Referenzsignal**, zuzüglich gleichen kurzen Vor-/Nachlaufs. Zahlenpaare gehören zu zwei getrennten vollständigen Läufen; abgebrochene Versuche werden nicht in deren Verlustzahlen hineingerechnet.

| Messung | Büro-AP, Service-AP an | Direkt über Service-AP | Büro-AP, Service-AP aus |
|---|---:|---:|---:|
| Vollständige Neun-Minuten-Läufe | 2 | 1 | 1 |
| RTP-Frames als verloren gezählt | 79 / 50 | 137 | 68 |
| Zusätzlich als verspätet gezählt, nicht zu Verlusten addieren | 17 / 4 | 8 | 31 |
| RTP-Pufferverwerfungen | 9 / 6 | 13 | 7 |
| RTP-Neusynchronisierungen | 14 / 10 | 18 | 11 |
| Mikrofon-Unterläufe an der Zentrale | 29 / 20 | 8 | 10 |
| Mikrofon-FIFO-Verwerfungen an der Zentrale | 25 / 13 | 3 | 5 |
| Fahrkorb-Wiedergabeunterläufe | 42 / 50 | 43 | 11 |
| Fahrkorb-FIFO-Verwerfungen | 0 / 0 | 0 | 0 |
| Fehlgeschlagene interne Speicheranforderungen | 82 / 109 | 107 | 9 |
| Übergabepuffer-Überläufe der Stations-Empfänger | 0 / 0 | 0 | 0 |
| Zusätzlich vorzeitig beendete Gesprächsversuche | 0 | 2 | 0 |

Die Empfängerzähler beschreiben Sprachframes und enthalten Folgen verspäteter Zustellung sowie begrenzter Pufferung. Sie sind kein direkter Nachweis entsprechend vieler auf der Funkstrecke verlorener IP-Pakete. Insbesondere können `late` und `lost` denselben Frame beschreiben; sie dürfen nicht addiert werden. Auch Unterläufe verschiedener Empfangsstufen dürfen nicht als unabhängige akustische Ausfallzeiten zusammengerechnet werden.

**Bewertung:** Der direkte Weg verringert im ersten vollständigen Vergleich die Mikrofon-Unterläufe und -Verwerfungen, verbessert aber weder den externen RTP-Zweig noch die Fahrkorb-Wiedergabe durchgehend. Zwei weitere direkte Gesprächsversuche wurden vorzeitig beendet. Eine Umstellung allein auf den Service-AP ist damit keine belastbare Lösung.

Mit ausgeschaltetem Service-AP wurden weniger lokale Unterläufe und erheblich weniger interne Speicherfehler beobachtet. Die RTP-Verlustzahl von 68 liegt jedoch zwischen den beiden Büro-AP-an-Läufen von 50 und 79. Eine klare Verbesserung des gesamten Sprachwegs ist deshalb auch dadurch nicht nachgewiesen. Das Ergebnis spricht für weitere Untersuchung des gemeinsamen Funk-/Speicher-/Empfangspfads, nicht für eine bereits behobene Ursache.

## Aufbau und Ablauf

Die Zentrale blieb in allen Fenstern über denselben Büro-WLAN-/Internetzugang mit der echten Pilotzentrale bei Hetzner verbunden. Es wurde ausschließlich die eigene begrenzte Pilot-Testgegenstelle verwendet; kein Operator-/PSTN-Notruf wurde ausgelöst.

- Büro-AP: Fahrkorb und Zentrale im Büro-WLAN, lokale Zieladresse des Fahrkorbs `192.168.1.49`.
- Direkter Service-AP: Fahrkorb an der Zentrale, lokale Zieladresse `192.168.88.1`; Fahrkorb-Adresse `192.168.88.2`, von der Zentrale ebenso gesehen, ein AP-Client.
- Service-AP aus: beide Geräte weiterhin im Büro-WLAN; AP-Funktion der Zentrale vor dem Gespräch über den vorhandenen geschützten Diagnosebefehl deaktiviert. Während des gesamten Fensters als inaktiv geprüft.

Zentrale durchgehend am selben Büro-BSSID auf Kanal 1; RSSI etwa −49 bis −46 dBm. Fahrkorb im Büro-WLAN etwa −40 bis −37 dBm, direkt am Service-AP etwa −37 bis −34 dBm. Vor jedem Fenster gleiche Neustartfolge und tatsächliche Bereitschaft beider Geräte geprüft. Gleicher Vollduplexbetrieb, ToS 160, gleiche Puffer und Referenzsequenzen, Status/Webabfrage etwa alle zehn Sekunden. Der Simulator war während der Gespräche zurückgestellt. Telemetrieintervall und gespeicherte Datensätze wurden nicht verändert; vor jedem Fenster wurde der vorhandene Rückstand abgearbeitet. Keine gezählten Telemetrieverwerfungen in den vollständigen Messfenstern.

Ursprünglich war Büro / direkt / direkt / Büro vorgesehen. Tatsächlich: Büro vollständig, direkt vollständig, direkt nach etwa acht Minuten beendet; weiterer direkter Versuch nach etwa viereinhalb Minuten beendet; Büro-Kontrolllauf vollständig; anschließend auf Nachfrage ein vollständiger Büro-Lauf mit ausgeschaltetem Service-AP. Die Abbrüche wurden nicht durch Wiederholen bis zu einem scheinbar erfolgreichen Ergebnis verborgen.

In der ersten Serie war der Service-AP für die eindeutige Testzuordnung vorübergehend umbenannt; anschließend wurden die Standardwerte wiederhergestellt. Weitere Fenster verwendeten den unveränderten Standardnamen. Funkkanal, Firmware, Referenzsignal und Überwachungsumfang blieben gleich. Die Clientzahl wurde vor jedem Fenster geprüft.

## Gesprächsabbrüche und Speicherbefunde

Die direkten Wiederholungen wurden bei etwa **476,99 s** beziehungsweise **269,42 s** als beendet erkannt. Die Zentrale war danach im Leerlauf, `media_ready` und Operatorverbindung waren aus, die Medien-Epoche wechselte. Geräte-Laufzeiten liefen weiter; keine Mikrocontroller-Neustarts und keine gezählten WLAN-Abmeldungen der Zentrale. Der genaue Beendigungszeitpunkt liegt zwischen zwei etwa zehn Sekunden auseinanderliegenden Statusabfragen. Ein ursächlicher Nachweis, welche Komponente den Abbruch auslöste, liegt nicht vor.

Beim ersten Abbruch waren 126 fehlgeschlagene Speicheranforderungen erfasst, beim zweiten 80. In den vollständigen Läufen dominierten Anforderungen über 860 Byte mit internen/DMA-Eigenschaften (`caps=2060`). Zeitliches Zusammentreffen ist ein relevanter Befund, aber noch kein Beweis der exakten Fehlerursache oder Aufrufstelle. Später freier Gesamtspeicher widerlegt eine kurze Knappheit oder Fragmentierung nicht.

Ein zusätzlicher Vorbereitungslauf startete kein Gespräch: Änderungen der Service-AP-Konfiguration wurden durch den vorhandenen Speicherreserveschutz abgewiesen. Er verlangt 32768 Byte, während etwa 31704 Byte verfügbar waren. Der Prüfclient wartete kürzer als die Schutzprüfung und sah deshalb einen Timeout. Beide öffentlichen Gerätekonfigurationen sowie aktiver und gespeicherter AP-Name wurden anschließend lesend als unverändert bestätigt. Die Schutzschwelle wurde nicht abgesenkt. Weitere Messungen benötigten keine AP-Konfigurationsschreibzugriffe. Dieser Vorbereitungsfehler ist kein Sprachpaketverlust.

## Akustischer Vergleich

PC-/Headset und Fahrkorbsprechstelle spielten und erfassten gleichzeitig die bekannten Auf- und Abwärtssequenzen über den tatsächlichen Hetzner-Sprachweg. Alle vollständigen Fenster enthalten serverseitig alle 27000 vorgesehenen Referenzframes, keine Quelltakt-Neusynchronisierung und keine fehlenden Sequenznummern des empfangenen Uplinks. Die größten gemessenen Quell-Sendepausen betrugen 88,25 / 91,71 / 54,24 / 62,89 ms in zeitlicher Reihenfolge der vollständigen Fenster. Die Testquelle war also selbst nicht ideal gleichmäßig; Quell- und Empfangsschwankungen müssen getrennt betrachtet werden.

Fehlende Uplink-Sequenznummern gleich null beweisen keine lückenfreie Mikrofonübertragung: Ein bereits an der Zentrale leerer Mikrofonpuffer kann durch fortlaufend nummerierte RTP-Frames mit Ersatzinhalt verdeckt werden. Deshalb werden Puffer- und Audiosignale zusätzlich ausgewertet.

Offline-Auswertung im Sprachband 300–3000 Hz, jeweils 68 Zeitabschnitte einschließlich eines letzten kürzeren Abschnitts. Die folgenden Werte sind **Energielücken-Kandidaten**, keine bestätigten zusammenhängenden Ausfallzeiten und keine Verständlichkeitsbewertung:

| Vollständiger Lauf | Abwärts auswertbare Abschnitte | Abwärts Kandidaten | Aufwärts auswertbare Abschnitte | Aufwärts Kandidaten |
|---|---:|---:|---:|---:|
| Büro, AP an, erster Lauf | 68/68 | 2680 ms | 66/68 | 1260 ms |
| Direkt über Service-AP | 67/68 | 1420 ms | 66/68 | 1620 ms |
| Büro, AP an, Kontrolllauf | 68/68 | 920 ms | 67/68 | 1100 ms |
| Büro, AP aus | 68/68 | 2300 ms | 66/68 | 1200 ms |

Aufwärts war die erste globale Anfangsreferenz in allen vier Fenstern nicht ausreichend korreliert. Spätere Abschnitte waren überwiegend auswertbar; die Kandidaten stammen nur daraus. Deshalb ist weder eine vollständige akustische Abnahme noch eine zuverlässige Rangfolge der Sprachverständlichkeit ableitbar. Auch abwärts sind schwankende Pegel und lokale Laufzeitänderungen von tatsächlichen Energieausfällen zu unterscheiden. Die geringeren FIFO-Unterläufe bei abgeschaltetem AP lassen sich nicht pauschal in entsprechend bessere akustische Gesamtqualität übersetzen.

Keine Capture-Warnungen oder übersteuerten PCM-Samples in den vollständigen Aufnahmen. Die vorzeitig beendeten direkten Fenster sind nicht als vollständige Aufnahmen in diese Tabelle eingerechnet. Beim ersten Abbruch wurde die lokale Mikrofonaufnahme nicht fertig exportiert; Serveraufnahme und Statusverlauf liegen vor. Beim zweiten wurde zusätzlich die lokale Teilaufnahme gesichert. Eine menschliche Gesprächs-, Echo- und Verständlichkeitsbeurteilung bleibt erforderlich.

## 5 GHz und eigenes WLAN

Beide verbauten ESP32-S3 unterstützen ausschließlich **2,4-GHz-WLAN**. Eine direkte 5-GHz-Verbindung und damit ein 5-GHz-Vergleich sind mit diesen Funkbausteinen nicht möglich. Das lässt sich nicht durch eine Firmwareeinstellung freischalten. Quelle: [Espressif ESP32-S3-Datenblatt](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf).

Beim gleichzeitigen STA-/AP-Betrieb folgt der Service-AP dem Kanal der WLAN-Verbindung der Zentrale. Der direkte Weg reserviert somit kein exklusives Spektrum und keinen unabhängigen Funkkanal gegenüber dem Büro-WLAN. Quelle: [Espressif AP-/STA-Kanalverhalten](https://docs.espressif.com/projects/esp-idf/en/v5.4.4/esp32s3/api-guides/wifi.html).

## Prüfgrenzen und Belege

Vier vollständige Neun-Minuten-Referenzfenster und zwei vorzeitig beendete direkte Fenster; kein mehrstündiger oder 24-Stunden-Nachweis. Nicht gleichzeitig gemessen und kleine Fallzahl; zeitlich veränderliche Funk-/Internet-/Serverlast bleibt eine mögliche Einflussgröße. Reales SPE, unabhängiges 4G, Stromausfall, physischer Notruftaster und externer Operator/PSTN gehören nicht zu diesem Vergleich. Es wurde keine neue Betriebsfreigabe erteilt.

Firmwarequellen erneut gegen den eingefrorenen Buildstand geprüft: 199 Dateien identisch. Fertige BIN-Identitäten und sämtliche Bootloader-/Partitions-/Firmware-Prüfsummen passen zu den vorhandenen vollständigen Flash-Rücklesebelegen. Beide installierten Versionsstände wurden am Ende erneut bestätigt. Testendpunkte wurden ausschließlich nach Zuordnungs-/Prüfsummenprüfung entfernt; Serveraufnahmen mit Datei-Prüfsummen gesichert. Alle Betriebseinstellungen wiederhergestellt.

Lokale Belege: `tmp/service_web23/ap_compare72/combined-analysis.json`, `final-firmware-evidence.json`, die jeweiligen `result.json`, `analysis.json`, `cleanup.json` unter `ap_compare72`, `ap_compare74` und `ap_compare75`, sowie `ap_compare75/final-type3-check.json` und `ap_compare75/final-health.json`. Der nicht gestartete Vorbereitungslauf unter `ap_compare73` bleibt als eigener fehlgeschlagener Prüfstand erhalten. Rohaufnahmen und ungefilterte Gerätekonfigurationen sind keine Releasebestandteile.
