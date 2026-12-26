# ELENA-Zentrale V0.11.17 – lokale Webbedienung

Copyright © 2026 Jörg Harzmann.

Die Waveshare ESP32-S3-Touch-LCD-4.3B-Zentrale stellt eine lokale Oberfläche für
Konfiguration, Diagnose und einen simulierten Aufzug mit fünf Haltestellen bereit.
Farben, Navigation, Statuskarten und Schachtdarstellung orientieren sich am
ELENA Simulation Lab. Darstellung und Animation laufen im Browser; die vorhandene
Aufzugssimulation läuft auf der Zentrale weiter, wenn der Browser geschlossen wird.
Der bisherige ESP32-Simulatorkern mit Normal-, Demo- und Handbetrieb bleibt erhalten.
Der zusätzliche Personenbetrieb des Pi-Labs ist in dieser Version nicht enthalten.

## Zugang

| Zugang | Standard |
|---|---|
| Service-WLAN | `ELENA-Service` |
| WLAN-Passwort | `elena123` |
| Webbenutzer | `admin` |
| Webpasswort | `elena123` |
| Service-Webadresse | `http://192.168.88.1:8080` |
| Betriebsnetz | `http://<IP-der-Zentrale>:8080` |

Die Zugangsdaten entsprechen den Pi-1-B-Standards. WLAN- und Webpasswort können
getrennt unter **Service-AP & Login** geändert werden. Ein leeres neues WLAN-Passwort
behält den gespeicherten Wert bei. Das Webpasswort wird mit Salz als SHA-256-Wert
gespeichert; es wird nicht über die Konfigurations- oder Diagnose-API ausgegeben.
Nach einer Webpasswortänderung verwendet die nächste Anmeldung das neue Passwort.

Der AP startet auch ohne konfiguriertes Betriebs-WLAN. Ein Browser auf dem Gerät
selbst, ein PC-Dienst und Internetzugang sind nicht erforderlich. Auf dem Handy bei
„WLAN ohne Internet“ verbunden bleiben. Sämtliche Webressourcen kommen vom ESP32.

Das Servicenetz wird getrennt vom Betriebsnetz gewählt. Standard ist
`192.168.88.1/24`; bei Überschneidung werden `192.168.89.1/24`, `172.31.77.1/24`
oder `10.239.77.1/24` verwendet. Nach DHCP-Adressänderungen kann sich deshalb die
Serviceadresse ändern. Die tatsächliche Adresse steht im USB-Status unter
`service_web.ap_ip` und im Webstatus. Die bisherige Zentralenadresse und die
Sprechstellen-Zieladresse werden dafür nicht geändert.

Der AP bietet DHCP für maximal zwei WLAN-Bediengeräte. Er stellt keine
Internetweitergabe bereit. AP und Betriebs-WLAN teilen sich ein Funkmodul;
bei gleichzeitigem Betrieb bestimmt das Betriebs-WLAN den Kanal.
Wenn Pi und Zentrale gleichzeitig `ELENA-Service` anbieten, kann das Bediengerät
das jeweils andere Gerät auswählen. In diesem Fall über das Betriebsnetz einen
eigenen AP-Namen für eines der Geräte speichern.

## Bedienung

- **Aufzug:** Zustand, Position, Geschwindigkeit, Tür, Last, Fahrten und
  Telemetriepuffer; Start, Stopp, Pause, Fortsetzen, Etagenrufe und neun Störungen.
- **Konfiguration:** Betriebs-WLAN, statische IP/DHCP, Verbundschlüssel,
  Simulator, ELENA-Telemetrie und SIP-/Spracheinstellungen. Die vorhandene
  Firmwarevalidierung wird wiederverwendet. Leere Geheimnisfelder behalten ihren
  bisherigen Wert. Gespeicherte Einstellungen gelten nach Neustart.
- **Diagnose:** Betriebsnetz, Sprechstellen, Sprachbereitschaft, Paketverluste,
  Medienabstände, Speicher, RTC, SD, I/O und Telemetrie. JSON-Download enthält
  keine Konfigurationsgeheimnisse. Die Gerätezeit kann über den vorhandenen
  RTC-Dienst auf die Browserzeit gesetzt werden; die Annahme eines Auftrags ist
  noch keine Bestätigung der RTC-Schreiboperation. Den anschließenden Zeitstatus prüfen.
- **Service-AP & Login:** Zugangsdaten verwalten. AP-Änderungen werden nach
  Neustart wirksam. Die Webanmeldung bleibt davon unabhängig.

Ein Simulator-Notrufzustand ist kein realer Sprachruf. Die Simulation steuert
keine realen Ausgänge. Ein realer Fahrkorbnotruf behält seinen bisherigen
Vorrang und hält den Simulator an; nach Gesprächsende bewusst fortsetzen oder stoppen.

## Vorrang und Ressourcen

HTTP läuft als niedrig priorisierter Task auf Kern 0. Sein Stack, die JSON-Dokumente,
Anfrage-/Antwortpuffer und die gespeicherte Konfigurationskopie liegen im PSRAM.
SIP, P100, AEC und Rufsteuerung verwenden weiterhin die bestehenden Pfade.
V0.11.17 korrigiert im RTP-Puffer den Wiederanlauf nach einem verspäteten
Paketblock: Ist der Puffer voll, kann ein frisches Paket desselben Stroms den
überalterten Rückstand verwerfen und die unten beschriebene Vorfüllung neu starten.
Duplikate, alte Pakete und fremde SSRCs dürfen diesen Neustart nicht auslösen.
Puffergröße und regelmäßiger Medienabstand bleiben unverändert.

`rtp_lost` zählt fehlende Frames zum Wiedergabezeitpunkt. Ein später eintreffendes
Paket kann zusätzlich `rtp_late` erhöhen; daraus folgt allein kein endgültiger
UDP-Paketverlust. Die Geräteprüfung unterscheidet diese Werte von tatsächlich
fehlenden RTP-Sequenznummern am PC. Bei einer Resynchronisation verworfene
Pufferinhalte und die erneute Vorfüllung werden nicht vollständig in `rtp_lost`
gezählt. Über USB sind zusätzlich `rtp_overflow` und `rtp_resyncs` lesbar; diese
Werte zählen Ereignisse, keine exakte Anzahl verworfener Audiosamples.
Statuswerte werden über eine begrenzte Kopie aus dem Steuerungstask übergeben.

Es gibt genau einen Befehlsplatz. Ein nicht rechtzeitig angenommener Auftrag
wird verworfen und darf später keine Nebenwirkung auslösen. Die Steuerung prüft
den Rufzustand erneut unmittelbar vor der Ausführung. Während anstehender Rufe,
Notrufe und Servicegespräche sind Änderungen, Scans und Webneustarts gesperrt.
Ein nachträglich eintreffender Ruf bricht einen bereits angeforderten
Webneustart ab. Die bestehenden Simulatorsperren gelten zusätzlich.

Die Liveansicht aktualisiert im Leerlauf ungefähr viermal pro Sekunde, im
Sprachbetrieb einmal pro Sekunde. Bei veralteten Daten sperrt der Browser die
Bedienung. Während Sprachbetrieb werden nur Statusanfragen bedient; das Laden
weiterer Webdateien und Konfigurationen wartet bis zum Gesprächsende.
Der Server begrenzt vollständige Statusantworten während Gesprächen insgesamt
auf zwei pro Sekunde mit zwei gleichzeitig zulässigen Anfangsantworten.
Überzählige Anfragen erhalten HTTP 429 mit einer kurzen Wartezeit; die Oberfläche
zeigt dabei den Sprachvorrang an.
Bei weniger als 24 KiB freiem internem RAM werden weitere große Anfragen abgewiesen.
Maximal drei HTTP-Verbindungen, begrenzte JSON-Größen und kurze Socket-Timeouts
begrenzen den zusätzlichen Bedarf.

## USB-Wiederherstellung

Der bestehende USB-Konfigurationszugang bleibt erhalten. Der zusätzliche Befehl

```json
{"id":1,"cmd":"service_web_reset"}
```

setzt ausschließlich die gespeicherten Service-AP- und Webzugangsdaten auf die
oben genannten Standards zurück. Er ist während Ruf-/Sprachbetrieb gesperrt.
Danach über USB neu starten. Betriebs-WLAN, Verbundschlüssel, SIP-Konto,
ELENA-Gerätezugang und Telemetriepuffer werden dabei nicht zurückgesetzt.

## Build und Prüfung

Der Zentralenbuild erfolgt über `tools/build_firmware_v11.py --target zentrale_43b`.
Für diesen separaten Zentralen-Stand vorher `ELENA_FIRMWARE_OUT` auf den absoluten
Pfad `output/software_v11_service_web` im Arbeitsbaum setzen. Das Flashskript
verwendet genau diesen geprüften Ausgabesatz. Zum Flashen sind die Abhängigkeiten
aus `pc/requirements.txt` erforderlich, insbesondere `esptool==4.11.0`.
Die Webquellen unter `firmware/include/service_web23_assets/` gehören zum
kanonischen Firmwareinventar. Der Build erzeugt deterministische gzip-Daten und
prüft deren tatsächliche Einbettung im fertigen Firmware-BIN zusätzlich zur
Binäridentifikation. HTML und Entry-JavaScript enthalten dieselbe öffentliche
Firmware-Buildidentität; auch diese wird im fertigen Image geprüft. Eine
gesonderte Webpartition ist nicht erforderlich;
die bestehende Partitionstabelle bleibt erhalten.

`tools/flash_service_web23.py --port <COM-Port>` prüft den aktuellen Buildbeleg,
alle drei Image-Prüfsummen und den Leerlaufzustand. Es schreibt ausschließlich
Bootloader, Partitionstabelle und Anwendung. Anschließend werden alle drei Images
blockweise zurückgelesen und vollständig verglichen. `--verify-only` wiederholt
diese Rückleseprüfung ohne erneutes Schreiben.

Hostprüfungen decken die bestehende Medien-/Notruflogik und die neue atomare
Befehlsübergabe ab. `tools/test_service_web23_ui.py` prüft die tatsächlichen
Webdateien gegen ausdrücklich simulierte API-Antworten in Desktop- und Handybreite.
Diese Browserfixtures sind kein physischer Sprachtest. Die jeweils tatsächlich
ausgeführten Geräteprüfungen und ihre Grenzen stehen im Auslieferungsordner
`Pruefungen`.


## Sprachvorrang und RTP-Zeitdiagnose ab V0.11.17

Die Zentrale leert die begrenzten RTP-Empfangsqueues zusätzlich unmittelbar vor
jedem Audioframe, auch innerhalb eines Aufholblocks. Während einer vorherigen
Audioberechnung eingetroffene Pakete können damit vor ihrer Wiedergabefrist
verarbeitet werden. Der Audiopuffer wird dafür nicht vergrößert. Die RTP-Ausfallprüfung
verwendet einen aktuellen, überlaufsicher verglichenen Zeitpunkt.

Die virtuelle Aufzugsbewegung wird bei jedem anstehenden/aktiven Ruf und bei
Servicegesprächen zurückgestellt. Es wird keine versäumte Simulationszeit nachgeholt.
Die bestehende Notruf-Haltsperre bleibt bestehen.

Über USB enthält `status.rtp_receive` Empfangsabstände, relative RTP-Laufzeitschwankung,
Unterläufe und unmittelbar vor der Wiedergabe nachgeholte Pakete. Die Messung benötigt
optionalen PSRAM und schreibt im Medienpfad weder Dateien noch Netzwerkdiagnosen.
Bis zu 256 Ereignisse werden gepuffert; zusätzliche Ereignisse werden gezählt.
RTP-Audioinhalte und Zugangsdaten werden dabei nicht gespeichert.

Nach Gesprächsende kann `rtp_diagnostic` mit `offset` und `limit` (maximal 16)
die gespeicherten Ereignisse auslesen. Während eines Rufs ist der Export gesperrt.
Jeder Eintrag enthält `[Mikrosekunden, RTP-Zeitstempel, Sequenz, Sequenzvorsprung,
Flags, Pufferbelegung]`. Flags: 1 Empfangsabstand über 40 ms, 2 verspätetes Paket,
4 Überlauf, 8 Resynchronisation, 16 fehlender Wiedergabeframe, 32 unmittelbar
vor Wiedergabe nachgeholter Frame. Zeitstempel sind lokale Anwendungszeitpunkte,
keine Funkmitschnitte. `dropped_events` kennzeichnet eine unvollständige Ereignisspur.


## Priorisierung auf der WLAN-Strecke

SIP, RTP, der authentifizierte Sprechstellenverbund und der Cloud-Sprachkanal
bekommen beim Öffnen ihrer Sockets IP-TOS 192 (IP-Präzedenz 6). Der gesetzte Wert
wird am Socket zurückgelesen. Beim Arduino-UDP-Wrapper wird ausschließlich der
gerade gebundene eigene Datagramm-Port gesucht; TCP-/HTTP-Sockets werden dabei
nicht verändert. Verbindungsparameter, Medienformate und die Pufferkapazität bleiben bestehen.
Die Priorisierung benötigt keine periodischen Abfragen im Medienpfad.

Der ESP32-S3-Treiber ordnet diese Präzedenz seiner WLAN-Sprachklasse ohne
AMPDU-Sammelübertragung zu. Das betrifft die von der Zentrale gesendeten Pakete.
Siehe [ESP-IDF: WLAN-QoS](https://documentation.espressif.com/projects/esp-idf/en/v5.5.1/esp32s3/api-guides/wifi.html#wi-fi-qos).

Im USB-Status geben `voice.rtp_priority`, `voice.sip_priority` und
`voice.station_priority` den verifizierten Wert an. `-1` bedeutet, dass keine
Bestätigung vorliegt. Eine fehlende Priorisierungsbestätigung sperrt nicht den
bestehenden Sprachweg. HTTP und allgemeine ELENA-Telemetrie behalten ihre
bisherige Verkehrsbehandlung.


## Wiedergabereserve und passende PC-Gegenstelle

Zentrale und PC-Gegenstelle V0.11.17 verwenden fünf Vorfüllschritte. Das ergibt
80–100 ms Reserve abhängig vom 20-ms-Raster, gegenüber vorher 40–60 ms.
Die zusätzliche Mindestverzögerung beträgt 40 ms; die Kapazität bleibt bei acht
Paketen. Im Vollduplexversuch gemessene Laufzeitschwankungen von rund 69 ms
überschritten die alte Reserve. Ein reproduzierter 65-ms-Verzögerungsblock
verursachte zuvor vier fehlende Frames und mit der neuen Reserve keine.
Verlustzähler bleiben aktiv; Audiodaten werden nicht durch erfundene Samples ersetzt.

Die Diagnose zeigt die Wiedergabereserve und den zurückgelesenen WLAN-Sprachvorrang.
Das passende portable Windows-Paket liegt unter
[ELENA-Konfiguration.exe](../output/software_v11_service_web/ELENA-Konfiguration/ELENA-Konfiguration.exe).
Für denselben verbesserten Empfang auf der PC-Seite dieses Paket verwenden.
Eine vorhandene Windows-Installation wurde nicht ersetzt; die physische
Fahrkorb-Firmware bleibt unverändert. Die vollständigen Geräteprüfungen stehen
im [Prüfbericht](../output/software_v11_service_web/Pruefungen/README.md).
