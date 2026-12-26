# Espressif-VoIP-Referenz für das Waveshare ESP32-S3-Board

Copyright (c) 2026 Joerg Harzmann.

## Zweck und Prüfgrenze

Geprüft wird ausschließlich **ESP32-S3**, konkret Waveshare ESP32-S3-Touch-AMOLED-1.32 mit 8 MB Flash und 8 MB OPI-PSRAM. Der Hersteller liefert eine SIP-Referenz; das Beispiel ist kein bereits abgenommenes ELENA-Notrufprodukt. Der eingefrorene Beta1-Stand und die gemessene PCMA101-Lösung bleiben als Rückweg erhalten. Der Benutzer hat nach der Softwarevorbereitung auch den vorübergehenden Firmwarewechsel der vorhandenen Sprechstelle freigegeben; ein zweites Board ist dafür keine technische Voraussetzung.

Die Untersuchung prüft einen eigenständigen SIP-Endpunkt im Fahrkorb. SIP/TLS und SRTP laufen direkt zwischen Fahrkorb und Hetzner-Asterisk; ein Pi kann weiterhin AP, IP-Router und Verwaltung bereitstellen. Bei der Vergleichsmessung soll zunächst das vorhandene Büro-WLAN erhalten bleiben, damit nicht gleichzeitig der AP gewechselt wird. Pi98 war bereits direkt über das bestehende zertifikatsgeprüfte WSS-Gateway angebunden; die native SIP/TLS-/SRTP-Variante ist ein weiterer eigener Aufbau.

## Geprüfte Softwarebasis

| Bestandteil | Festgelegter Stand / Ergebnis |
|---|---|
| Herstellerbeispiel | `adf_examples` 0.2.8~2, `sip_cli`; ursprüngliches ESP32-S3-Beispielprofil `esp32_s3_korvo_2_3` |
| Protokollkern | `esp_media_protocols` 1.0.3; vorkompilierter Kern mit öffentlicher RTC-Schnittstelle |
| Höhere SIP-Serviceschicht | `esp_sip_service` 0.5.0, Quelltext geprüft |
| Board-Konfiguration | `esp_board_manager` 0.7.0; eigenes Waveshare-Audioprofil, validiert und C-Code erzeugt |
| SDK / Werkzeugkette | Isoliertes ESP-IDF5.5.5, Xtensa GCC14.2; bestehende ELENA-Buildumgebungen nicht verändert |
| Grundlegender API-/Linktest | ESP32-S3-Build mit tatsächlicher Referenz auf `esp_rtc_service_init`, `ESP_RTC_SRTP_REQUIRED` und Zertifikat-Bundle erfolgreich; keine Hardware-/Audiofunktionsprüfung |
| Identifizierter Gesamtbuild | Offizielles Ziel `fahrkorb_132_sip102_reference` erfolgreich; alle drei Flash-BINs mit privaten vollständigen SHA256-Belegen geprüft |

Originalarchive sind per SHA256 festgelegt; Herstellerhinweise und Lizenzen bleiben in den Originalen und angepassten Kopien erhalten. Relevante Komponenten haben eine auf Espressif-Produkte beschränkte Lizenz. Ihre Bibliotheken werden nicht auf die Pi-CPU übertragen. Downloads und feste Prüfsummen stehen in [sources.json](../firmware/scripts/voip_reference102/sources.json), die aufgelösten Komponenten in [dependency-pins.json](../firmware/scripts/voip_reference102/dependency-pins.json).

## Konkrete Waveshare-Anpassungen

| Funktion | Einstellung |
|---|---|
| Ziel / Speicher | ESP32-S3, DIO80, 8-MB-Flash, OPI-PSRAM80 |
| Codec | ES8311, physisch I2C-Adresse0x18; Board-Manager-Adressformat0x30 |
| I2C | SDA47, SCL48 |
| Audioversorgung / Endstufe | GPIO16 zuerst aktivieren; GPIO46 startet stumm |
| I2S0 Vollduplex | MCLK38, BCLK39, WS41, Ausgang42, Eingang40; gemeinsame ADC-/DAC-Taktkonfiguration, zwei Slots im TDM/Philips-Modus |
| Referenzformat | PCMA64, 8kHz mono; zunächst physisch8kHz/16Bit I2S |
| Sonstige Peripherie | Keine Kamera-/Display-/SD-/RTC-Initialisierung im reinen Audioprofil |
| Konfiguration | Keine Zugangsdaten im Quellpaket; USB-Serial/JTAG-Konsole; bisheriger NVS-Ort beibehalten, kein automatisches Löschen bei NVS-Fehler |

Die bisherige Fahrkorbanwendung arbeitet physisch mit16kHz/32Bit und Resampling. Dass die Referenz mit8kHz/16Bit auf diesem ES8311 gleichzeitig aufnehmen und wiedergeben kann, muss deshalb am Board bestätigt werden. Die Profilvalidierung ersetzt diese elektrische und akustische Prüfung nicht. RTC/SD werden durch diesen Audioversuch weder umverdrahtet noch formatiert; ihr späterer Parallelbetrieb bleibt ein eigener Integrationstest.

Die Vorbereitung korrigiert außerdem drei konkrete Stellen im Herstellerbeispiel beziehungsweise dessen Anbindung:

1. Audio-only-Kompilierung: Kamera-/Display-Namensmakros werden auch auf Boards ohne diese Geräte definiert. Die Namensprüfung im Beispiel aktiviert damit unerwünschte Blöcke; im Sitzungsmodul stehen weitere unbedingte Referenzen. Der Port prüft stattdessen die tatsächlichen Kamera-/Display-Konfigurationsflags und lädt die erzeugten Board-Feature-Defaults ausdrücklich in CMake.
2. TLS-Vertrauen: Die höhere SIP-Serviceschicht0.5.0 setzt das öffentliche RTC-Feld `crt_bundle_attach` nicht. Die Testkopie reicht das Zertifikat-Bundle durch. Dazu kommen Zeitsynchronisation und eine Startprüfung für gültige Systemzeit; Zertifikatsprüfung wird nicht abgeschaltet. Das ist eine für unseren Zugang erforderliche Anpassung, kein Nachweis einer ausnutzbaren Schwachstelle des Protokollkerns.
3. Vergleichbare Medien: Festes PCMA64 ohne Video, TLS und verpflichtendes SRTP; abweichende CLI-Startoptionen werden abgewiesen. WLAN-Energiesparen wird wie in der bisherigen Messfirmware abgeschaltet.

Der Code liegt in [firmware/scripts/voip_reference102](../firmware/scripts/voip_reference102/README.md). Die erste vollständige Auflösung wählte ESP-DL3.3.17; darin fehlt die von ESP-SR2.5.5 benötigte Datei `cmake/compile_register.cmake`. Mit dem festgelegten offiziellen ESP-DL3.3.12 ist sie vorhanden. Außerdem wurde die Windows-Kommandozeilenlänge durch CMake/Ninja-Response-Dateien berücksichtigt. Die fehlgeschlagenen Versuche bleiben erhalten. Gewöhnliche Compile-Proben bleiben ausdrücklich nicht auslieferbar. Ein für den Boardversuch bestimmter Build läuft ausschließlich über `tools/build_firmware_v11.py` und erhält die reguläre deterministische Binäridentität, vollständige BIN-Prüfsummen und den privaten Artefaktbeleg. Alte Messartefakte werden weiterhin gegen ihren gesicherten ursprünglichen Quellstand geprüft.

## Herstellerreferenz: belegte Fähigkeiten und offene Punkte

SIP-Anmeldung, Rufauf-/abbau, Vollduplex, G.711A/U, Opus sowie SIP über UDP/TCP/TLS und SDES-SRTP sind dokumentiert beziehungsweise in den öffentlichen APIs vorhanden. Das beweist noch keine stabile Umsetzung auf unserem Board. Insbesondere:

- Das SIP-CLI-Beispiel deaktiviert den AI-/AFE-Eingang und enthält damit standardmäßig **keine aktive AEC**. Für eine Freisprech-Notrufsprechstelle ist eine passende Echo-Unterdrückung mit Wiedergabereferenz vor dem eigentlichen Vollduplextest zu integrieren und zu prüfen.
- Die öffentliche RTC-Audioempfangsschnittstelle liefert Daten und Länge, aber keine RTP-Sequenznummer oder RTP-Zeitstempel. Die Serviceschicht erzeugt Audio-PTS in20-ms-Schritten pro Callback. Daraus kann kein nachgewiesener adaptiver Jitterpuffer oder vollständiger Umgang mit fehlenden RTP-Frames abgeleitet werden. Der geschlossene Kern wird dadurch weder als fehlerhaft noch als PLC-frei erklärt; diese Eigenschaften müssen funktional getestet oder vom Hersteller bestätigt werden.
- Die öffentliche G.711-Decoder-Konfiguration enthält nur die Kanalzahl. Eine aktive G.711-Verlustverdeckung ist damit nicht belegt. Ein leerer Puffer mit Nulldaten ist keine sprachbasierte PLC.
- Der Audio-Cache von32KB im Beispiel ist eine Kapazitätsgrenze, **keine belegte Anfangsreserve oder gemessene Sprachlatenz**. Er wird nicht als Empfehlung für mehrere Sekunden Sprachpuffer übernommen.
- Die veröffentlichte geringe SRAM-/CPU-Tabelle betrifft den Protokollteil. Sie ist kein Speicherbeleg für WLAN, TLS/SRTP, AEC, Codec, I2S, Tasks und Webverwaltung zusammen.
- Notruftaster, ELENA-P100, Operatorzustand, Rufpriorität, Wiederholungen und zentrale Webverwaltung fehlen im SIP-CLI-Beispiel. Die vorliegende Referenzvorbereitung ersetzt diese Anwendungsteile nicht.

## Pilotserver und vergleichbarer Test

Die lesende Ausgangsprüfung ergab Asterisk22.12.0, aktives SRTP-Modul und keine aktiven Kanäle. Bisherige PJSIP-Transporte waren WSS und privates/VPN-UDP. Anschließend wurde ein eigener begrenzter Testzugang vorbereitet: TLS auf TCP15084, separates authentifiziertes Konto mit Büro-Quell-IP-Beschränkung, PCMA und verpflichtendes SRTP. Der Bring-up-Kontext bietet ausschließlich einen auf90s begrenzten Medien-Echotest; er ersetzt den ELENA-P100-/Operatorablauf nicht. Bestehende Geräte-/Operatorzugänge und das Asterisk-Image wurden dabei nicht ersetzt.

Für diesen isolierten Versuch wird ein eigener Test-CA-Vertrauensanker verwendet; nur dessen öffentliches Zertifikat gelangt in den Testbuild. Private Schlüssel bleiben am Server. Hostname und Zertifikat wurden vom Server aus sowohl gegen die Containeradresse als auch die öffentliche Serveradresse erfolgreich geprüft (TLS1.2). Von PC **und Pi** scheitert die Verbindung hingegen mit TCP-Zeitüberschreitung. Der tatsächlich veröffentlichte Dockerport ist geprüft. Ein14-s-Mitschnitt im Server-Hostnetz sah881 Frames, keine Capture-Verluste und kein passendes TCP15084-Paket der Büroquelle während der Versuche. Das grenzt die Blockade auf den Weg vor dem Serverbetriebssystem ein; Büroausgang und vorgelagerte Hetzner-Firewall sind damit noch nicht einzeln getrennt. Diese neue Zugangssperre erklärt die alten RTP-Lücken nicht. Eine gezielte Netzfreigabe beziehungsweise administrativer Zugang wurde beim Benutzer angefragt.

Die Testkonfiguration und ihre Rücknahme werden vor Seiteneffekten durch den Herkunfts-Guard geprüft; übertragene Quellen und Konfigurationen sind per SHA256 zugeordnet. Die Rücknahme darf nur eigene, unveränderte Dateien entfernen und keine fremden laufenden Rufe unterbrechen. Das vorhandene WSS-Gateway lässt sich weiterhin nicht durch Eintragen seiner HTTPS-Adresse in einen SIP/TLS-Client nutzen.

Ein zweites ESP32-Board wäre ausschließlich eine getrennte Testsprechstelle beziehungsweise ein sofort verfügbarer Rückfallstand. Die Gegenstelle ist **der Hetzner-Asterisk mit der kontrollierten bisherigen Testgegenstelle**, nicht zwingend ein zweiter ESP32. Mit nur einem Board ist der Versuch möglich, aber während des Referenzversuchs ist die bisherige Notrufanwendung auf diesem Board nicht verfügbar. Vor Wechsel sind echte Rufruhe, frische vollständige private Flash-/Konfigurationssicherung, geprüfter Testbuild und gesicherter Rückweg nötig. Nach einem reinen SIP-Bring-up wird die vollständige bisherige Notrufanwendung wiederhergestellt.

Für die eigentliche Vergleichsreihe gelten: gleiche PCMA64-Testquelle, Vollduplex, zunächst gleicher Büro-AP/gleicher Internetzugang,24×300s Netto-Referenzsprache,540-s-Einzelruf und echte Wiederanlauftests. Server-RTP-Sequenzen und Nutzdatenvollständigkeit, verspätete Frames, Audio-/I2S-Unter-/Überläufe, SRAM-Minimum/größter Block, CPU/Taskbedarf und zusätzliche Verzögerung müssen getrennt gemessen werden. Fehlgeschlagene Läufe bleiben ausgewiesen. P100-/Notrufprüfungen und akustische Gesamtlatenz/Echo ergänzen die Medienmessung. Ohne passende neue Beobachtungszähler ist der neue Lauf nicht vollständig mit Pi101 vergleichbar.

Eine Verbesserung des Gesamtpfads belegt zunächst die Qualität dieses Aufbaus; da Protokoll, Puffer, Audiofront und Ort der Verarbeitung wechseln, lokalisiert sie allein keine alte Verlustursache. Native RTP-/SRTP-UDP-Medien vermeiden die TCP-Nachlieferungswartezeit des bisherigen WSS-Medienpfads. Sie können Funkverluste oder mehrsekündige Internetunterbrechungen jedoch nicht verhindern.

## Weitere standardisierte Verbesserungsansätze

| Ansatz | Bewertung für ELENA / nächste Prüfung |
|---|---|
| Eigene RTP-Audiosequenz und Zeitstempel, RTCP | Basis für Verlust-/Reihenfolgediagnose und zeitgerechte Wiedergabe; Audiozeitachse vom Statusverkehr trennen. Im Referenzkern funktional nachweisen. |
| Begrenzter adaptiver Jitterpuffer und G.711-PLC | Bevorzugte nächste Medienverbesserung. Reserve nach Verzögerungsverteilung und Latenzbudget bestimmen; einzelne fehlende Frames verdecken, keine verlorene Originalsprache vortäuschen. |
| RFC2198-Redundanz | Nur nach SDP-/Gegenstellen-Interoperabilitätsprüfung. Ein vorheriger20-ms-PCMA-Frame als Kopie verdoppelt den Sprachpayload auf128kbit/s und braucht rechtzeitigen Folgeempfang; keine Hilfe gegen lange Ausfälle. |
| Opus mit Inband-FEC | Eigener Folgetest mit passender Codec-/Serverunterstützung, zusätzlicher CPU-/SRAM- und Latenzmessung. Nicht gleichzeitig mit dem ersten PCMA64-Vergleich ändern; vorhandenes Asterisk-Opus-Transcoding ist nicht belegt. |
| WLAN-QoS / Energiesparen | Wachbetrieb beibehalten. Tatsächliche Funkpriorität messen. Frühere ELENA-Messungen mit TOS160/AC_VI gegenüber192/AC_VO berücksichtigen; höherer nomineller Vorrang war nicht automatisch besser. |
| Absolute Audiotaktung, begrenzte Warteschlangen, Tasktrennung | Bereits gewonnene ELENA-Erkenntnisse beibehalten. Verspätete Sprache nicht unbegrenzt aufstauen; Audio/Notruf vor Web/Simulator. Die Referenz muss dies unter Last bestätigen. |
| Später SPE / 4G | SPE entfernt die lokale Funkstrecke, aber keine Codec-/DMA-/SRAM-/Planungsfehler.4G bleibt ein variabler externer Weg; Verzögerungs-/Verlustinjektion und Wiederanlauf bleiben erforderlich. |

## Quellen

- [Offizielles SIP-CLI-Beispiel](https://components.espressif.com/components/espressif/adf_examples/examples/sip_cli)
- [Espressif Voice-Call-Lösung](https://docs.espressif.com/projects/esp-adf/en/latest/solution-center/voice-call.html)
- [RTC/SIP-Protokoll1.0.3](https://components.espressif.com/components/espressif/esp_media_protocols/versions/1.0.3/readme)
- [Board Manager0.7.0](https://components.espressif.com/components/espressif/esp_board_manager/versions/0.7.0/readme)
- [RTP/RTCP, RFC3550](https://www.rfc-editor.org/rfc/rfc3550.html)
- [G.711 mit AppendixI zur Verlustverdeckung](https://www.itu.int/ITU-T/recommendations/rec.aspx?rec=5065)
- [RTP-Redundanz, RFC2198](https://www.rfc-editor.org/rfc/rfc2198.html)
- [WebRTC-FEC/Opus, RFC8854](https://www.rfc-editor.org/rfc/rfc8854.html)

## Abschließender Prüfstand

Der vollständige Waveshare-Build ist erfolgreich: Anwendung **2494624Byte**, Bootloader20848Byte, Anwendungspartition6MiB mit rund60% Reserve.50 Registry-Komponenten und die vollständige SDK-Konfiguration sind festgelegt. Die fertig erzeugten Bootloader-/Partitions-/Anwendungsdateien werden vor Übertragung gemeinsam geprüft; der private Beleg enthält alle drei vollständigen SHA256-Werte. Die vollständige Bootloader-Struktur und die Partitionstabelle werden zusätzlich validiert. Der ursprüngliche private Prüfer wurde vor dieser Verschärfung mit Begründung und Originalkopie gesichert; bestehende Identitäts-/Quellprüfungen bleiben wirksam.

**Erster tatsächlicher Boardversuch:** Referenzbuild `a2100b9c34529c8458e08ff22ae28db7c3bdb4291289164028c07267eed5a124` wurde auf der vorhandenen Sprechstelle installiert und alle drei BINs tatsächlich zurückgelesen. Boot, USB-Diagnose, bisheriges Büro-WLAN und SNTP funktionierten. RSSI−45dBm, Kanal1. Die SIP-Anmeldung scheiterte mit `esp-tls: select() timeout`, passend zum separat nachgewiesenen Zugangsproblem. Es gab keinen Sprachruf; Nullwerte bei Medienzählern sind deshalb kein Verlustfreiheitsnachweis.

Dieser Versuch zeigte außerdem zwei `ESP_ERR_NOT_SUPPORTED`-Meldungen bei der Mikrofon-Kanalordnungsabfrage. Die Ursache wurde im Quelltext eingegrenzt: Der Capture-Service öffnet für die Erkennung zunächst16kHz mono. Das Codec-Öffnen ist erfolgreich; die anschließende Standard-I2S-Abfrage fordert eine Ein-Slot-Zuordnung an, während der ES8311-Treiber für diesen Modus nur eine Zwei-Slot-Zuordnung beschreibt. Der Capture-Fallback behandelt an dieser Stelle nur vier Kanäle. Dieser neue Referenzport-Befund ist von den alten ELENA-Übertragungslücken zu unterscheiden.

Der Port wurde deshalb auf die ebenfalls vom Hersteller für den ES8311 verwendete Zwei-Slot-TDM/Philips-Anbindung umgestellt. Deren Map-Query-Pfad erweitert einen logischen Monokanal ausdrücklich auf zwei physische Slots mit Auswahl des ersten Kanals. GPIO, PCMA64 und Sicherheitsvorgaben bleiben gleich. Der korrigierte Build **`7e631fe86e8d2b0827e305cc00c74a0855226ee5182aad11964676b4aa3d0b2e`** ist vollständig kompiliert und mit drei BIN-Belegen geprüft. Auch dieser Build wurde auf der vorhandenen Sprechstelle installiert und alle drei tatsächlichen BINs zurückgelesen. **Die zwei Kanalabfragefehler treten nicht mehr auf; die Erkennung meldet korrekt `mic_layout: M ch: 1`.** WLAN und SNTP funktionieren erneut. Die Sitzungsinitialisierung gelingt; die SIP-Anmeldung scheitert weiterhin am Verbindungs-Timeout. Es wurde deshalb kein nativer Sprachruf aufgebaut. [Kanalordnungsprüfung beider Varianten](../tmp/service_web23/sip102/audio-layout-check.json).

Beim ersten Versuch wurden vor jedem Wechsel alle8MiB Flash privat gesichert. Nach dem Referenzversuch wurden **sämtliche8388608Byte** des ursprünglichen Flashstands wiederhergestellt und vor dem Normalstart bytegenau zurückgelesen; die Konfiguration stimmt überein. Fahrkorb `0.11.28-pcma101` und Pi `Pi3-Central-0.1.9-pcma101` wurden wieder rufbereit. Der anschließende echte P100-Kontrollruf der bisherigen Anwendung war **im ersten Versuch erfolgreich**. [Erster Boardversuch](../tmp/service_web23/sip102/board-check.json), [P100 nach Rückkehr](../tmp/service_web23/sip102/restored-p100-check.json).

Nach dem zweiten Versuch wurden nochmals die frische vollständige8-MiB-Sicherung und die unveränderte Konfiguration wiederhergestellt. Der gesamte Flash wurde erneut bytegenau zurückgelesen; Fahrkorb-AEC und Pi-Rufbereitschaft sind wieder vorhanden. **Auch der zweite abschließende echte P100-Kontrollruf der bisherigen Anwendung war im ersten Versuch erfolgreich.** Damit wurden beide begrenzten Referenzversuche mit geprüfter Rückkehr beendet. [Zweiter Boardversuch und Rückkehr](../tmp/service_web23/sip102/board-check-tdm.json), [Abschließender P100-Kontrollruf](../tmp/service_web23/sip102/restored-p100-tdm-check.json).

Speicher-Snapshots des korrigierten Referenzbuilds, in Byte:

| Phase | Intern frei | Internes bisheriges Minimum | Größter interner Block | PSRAM frei | Tasks |
|---|---:|---:|---:|---:|---:|
| USB-Diagnose nach Start, vor WLAN-Anmeldung | 124975 | 81856 | 73728 | 8309204 | 10 |
| Büro-WLAN und Zeit synchronisiert | 124007 | 81856 | 73728 | 8307980 | 10 |
| Medien-/SIP-Sitzung initialisiert, Anmeldung noch ausstehend | 118679 | 81856 | 73728 | 8260540 | 13 |

Nach Registrierung der Diagnose wurden in diesen Fenstern keine fehlgeschlagenen Reservierungen erfasst. **Das ist keine SRAM-/CPU-Freiprüfung unter Sprache:** Es gab noch keine angemeldete SIP-Verbindung und keinen aktiven SRTP-Sprachruf; AEC, P100, Display und Webverwaltung sind in der Referenz nicht integriert. Die2,49MB Anwendungsgröße bezeichnen Flashspeicher und werden nicht als SRAM-Verbrauch gerechnet. Die Callback-/Cachezähler ersetzen keine RTP-Sequenz- oder I2S-Wiedergabelückenmessung.

Der vorbereitete Testzugang am Pilotserver bleibt mit eigenem Konto, Quell-IP-Beschränkung, TLS und verpflichtendem SRTP für die angefragte Netzfreigabe eingerichtet. Der zeitlich begrenzte Header-Beobachter ist beendet; es läuft kein Referenzruf. Das Rücknahmewerkzeug für die eigenen, per SHA256 zugeordneten Testdateien ist vorbereitet. Der bisherige WSS-Zugang und die normalen Geräte-/Operatorprofile bleiben erhalten. Der lokal abgelegte [Referenz-Testbuild](../output/ELENA_VoIP_Reference102/README_DE.txt) ist als unvollständiger Laborstand gekennzeichnet und enthält keine Zugangsdaten oder privaten Belege.

Die bisherige Notrufanwendung bleibt der Betriebsstand nach den begrenzten Referenzversuchen. Der native Pilot-Sprachvergleich ist noch offen: externer SIP/TLS-Zugang, gleichwertige Medienbeobachtung, AEC-/P100-/Operator-/Bedienintegration und akustische Abnahme sind für ihre jeweiligen Prüfumfänge noch erforderlich. Ein neuer zweistündiger Sprachlauf wurde hier nicht durchgeführt.


### Native VoIP-Integration103 – laufende Prüfung am 22.12.2026

Nach Freigabe von TCP15084 ist die Verbindung mit Hostnamen-/Zertifikatsprüfung tatsächlich möglich. Ein kurzer nativer SIP/TLS-/SRTP-Ruf auf dem ESP32-S3 war erfolgreich; daraus folgt noch kein Dauerlaufnachweis. Die neue Integration ergänzt Espressif-AEC mit Mikrofon-/Lautsprecherreferenz, P100, Sitzung/Sequenz-gebundene Leitstellenfreigabe, Notrufzustand und Touch-Bedienung sowie ein privates Wiederanlaufprofil. Der Testpfad ist Fahrkorb → Büro-AP → Hetzner direkt, ohne Pi-Medienweiterleitung und ohne zusätzlichen Service-AP. Die Pi-Webverwaltung ist damit noch nicht vollständig integriert. Eingehende Rückrufe werden in diesem Versuch abgewiesen; keine Produktionsfreigabe.

Vorversuche bleiben Teil des Ergebnisses: Die erste AEC-Startbedingung wartete auf mehr Blöcke als der Vorlaufpuffer zuließ und wurde korrigiert. Ein weiterer Versuch scheiterte am zu kurzen WLAN-/SNTP-Wartefenster des Testskripts. Beim anschließenden P100-Test wurden13 TX-Audioframes wegen einer zu lange gehaltenen Diagnosesperre stumm ersetzt; P100 scheiterte nach drei Versuchen. Ursache: UART-Ausgaben unter der Anwendungssperre und eine auf null Scheduler-Ticks gerundete2-ms-Wartezeit. Diagnoseausgaben erfolgen jetzt außerhalb der Sperre; Audiocallbacks warten mindestens einen Tick. Der Fehler wird nicht als Netzwerkverlust gewertet.

AEC benötigt nach tatsächlicher Startmessung weiterhin37752Byte internen Speicher und110128Byte PSRAM, zusätzlich5120Byte internen PCM-Speicher. Eine vollständige Verlagerung der AEC in PSRAM ist nicht belegt. Im fehlgeschlagenen integrierten P100-Vortest waren41375Byte intern frei, Minimum18004Byte, größter Block19456Byte; keine fehlgeschlagene Reservierung. Das ist noch kein Dauerlastwert. Die Rückkehr zur vorherigen PCMA101-Firmware erfolgte jeweils über vollständige8-MiB-Wiederherstellung mit bytegenauer Rückleseprüfung und unveränderter Konfiguration. Der Kontrollruf nach dem letzten Fehlversuch war im ersten Versuch erfolgreich.

Der korrigierte Build `0c880b6c77f36184335b633ffbe6c802a03c641b045237bec4c285b5b15ccb2d` ist einschließlich aller drei fertigen BINs und unveränderlicher Quellkopie geprüft. Kurzprüfung,24×300s Referenzquelle,540-s-Einzelruf und Wiederanläufe sind beauftragt. **Zum Zeitpunkt dieses Eintrags ist noch kein neuer zweistündiger Lauf abgeschlossen.** Akustische AEC-Wirkung, Verständlichkeit und Gesamtlatenz benötigen weiterhin eine akustische Messung; digitale Zähler ersetzen diese nicht.


### Prüfunterbrechung: Pi-Erreichbarkeit, 22.12.2026

Der korrigierte Firmwarebuild0c880b6c ist weiterhin unverändert. Zwei anschließende Hardwarevorversuche erreichten noch keinen SIP-/Sprachruf: einmal wurde der lange SIP-Startbefehl an der USB-Konsole geteilt; bei der folgenden Skriptanpassung wurde irrtümlich nur CR statt des erforderlichen CRLF gesendet. Diese Abbrüche betreffen die Teststeuerung und sind keine erfolgreichen Sprachmessungen. Die nächste vorbereitete Steuerung verwendet langsame byteweise Übertragung mit CRLF und begrenzte Wiederholung idempotenter Diagnoseabfragen.

Nach dem letzten Versuch wurde der gesamte ursprüngliche8-MiB-Flash bytegenau zurückgelesen und mit der frischen Ausgangssicherung verglichen. Eine unabhängige USB-Prüfung bestätigt Firmware0.11.28-pcma101, unveränderte Konfiguration, WLAN verbunden, AEC bereit und keinen AEC-Fehler. **Der Pi unter192.168.1.49 ist jedoch weder per Web-UI, SSH noch Ping erreichbar; auch die Sprechstelle meldet `central_link=false`. Der gesamte bisherige Notrufweg ist deshalb aktuell nicht bereit.** Das Büro-Gateway antwortet. Die Ursache der Pi-Nichterreichbarkeit ist offen; die neue Kampagne hatte noch keinen Pi-Neustart ausgeführt. Der Benutzer wurde um Prüfung von Strom und LAN gebeten. Der automatische nächste Firmwareversuch blieb folgerichtig gesperrt.

**Noch kein neuer Zweistunden-Dauerlauf, kein540-s-Sprachruf und keine neue Wiederanlaufkampagne abgeschlossen.** Für den korrigierten integrierten Build sind P100 auf Hardware, Leitstellenfreigabe, vollständiger Vollduplex und AEC-Referenzsignal noch nachzuweisen. Die zuvor erfolgreichen Rückkehr-Kontrollrufe gehören zur bisherigen Anwendung. Der Test der exakten aktuellen Policy-Quelle besteht: P100-Wire-Handshake, verzögerte Antwort, Pflicht zu geschützten Medien, Operatorzustand einschließlich Sitzung/Sequenz, Unterbrechung und Fristen. Die digitalen Messungen ersetzen weiterhin keine akustische AEC-/Latenzprüfung.

Eine isolierte, vom Pilotnetz getrennte Verzögerungsprüfung bestätigte100ms nur für den ausgewählten UDP-Datenstrom (gemessen100,13–100,23ms), während unpassender Verkehr unter0,06ms blieb. Die Testwarteschlange wurde entfernt. Es wurde damit noch keine Verzögerung in den Pilot-Sprachweg injiziert.

Beleg zur unabhängigen Wiederherstellungsprüfung: [Status](../tmp/service_web23/sip102/restoration-independent7b.json). Die fehlgeschlagenen Teststeuerungsversuche bleiben separat erhalten; ihr Gesamtergebnis wird nicht nachträglich auf erfolgreich gesetzt.


Die Prüfung wird anschließend entsprechend der tatsächlichen Topologie aufgeteilt: Der native Fahrkorb→Hetzner-Weg benötigt den Pi nicht als Mediengegenstelle. Deshalb werden SIP/P100, nativer Vollduplex-Dauerlauf und Fahrkorb-Wiederanlauf unabhängig weiter versucht. Vor Übertragung gelten weiterhin Rufruhe der Sprechstelle, keine aktiven Pilotkanäle, vollständige frische Flashsicherung, Quellen-/Artefaktprüfung und Rücklesevergleich. Die Nichterreichbarkeit des Pi wird dabei ausdrücklich beibehalten; sie gilt weder als bestandener Pi-Neustarttest noch als Bereitschaft der bisherigen vollständigen Notruflösung. Diese beiden Nachweise benötigen weiterhin den Pi.


### Native Integration103: weitere Vorprüfungen, 22.12.2026

Die bisherige Fahrkorb-/Pi-Anwendung wurde nach jeder Hardwareprüfung vollständig zurückgesichert. Der vorübergehend nicht erreichbare Pi ist wieder online; der Benutzer hat dies bestätigt. P100-Kontrollrufe der bisherigen Lösung waren vor und nach Einrichtung des neuen Kontrollendpunkts im ersten Versuch erfolgreich.

Beim nativen Build0c880b6c war ein P100-Kontrollruf im zweiten Versuch erfolgreich; die Leitstellenfreigabe zur Sprache blieb aus.22 TX- und1 RX-Audioframe wurden intern stumm ersetzt. Der unabhängige Servermitschnitt enthielt4422 RTP-Headerdatensätze ohne fehlende Sequenzen, Duplikate oder Umordnung und ohne Capture-Verluste. Die größten Ankunftspausen Richtung Server betrugen etwa201ms. Die Softwarefehler sind damit von Paketverlusten zu trennen.

Die DTMF-Auswertung wurde aus der gemeinsamen Anwendungssperre gelöst; NVS-Schreiben und Diagnoseausgabe halten diese Sperre ebenfalls nicht mehr. Die Firmware misst nun Halte-/Wartezeiten und DTMF-Arbeit. Umfangreiche SIP-Paketprotokollierung ist im headless Sprachbetrieb abgeschaltet. Die bisherigen beiden Empfangsadapter bestehen denselben Software-P100-/Freigabe-/Fristentest mit aktiven Assertions. In einer nachfolgenden Vorprüfung lag die gemessene Sperrhaltezeit unter0,5ms; sie erreichte jedoch noch keinen Medienruf und ist deshalb kein Sprachlastnachweis.

Die Anwendung erhält von der gepinnten SIP-Bibliothek leere MESSAGE-Inhalte trotz vom Server gesendeter JSON-Nachrichten. Die ELENA-spezifische Leitstellenfreigabe wurde deshalb auf authentifiziertes HTTPS verlegt; Sprache bleibt direktes SIP/TLS plus verpflichtendes SRTP/PCMA64. Sitzung, Sequenz und expliziter Operatorzustand bleiben erforderlich. Ein eigener eng begrenzter Testendpunkt erlaubt ausschließlich die Abfrage der Referenzsprechstelle. Sieben Softwaretests prüfen Anmeldung, Sitzungszuordnung, echte Operatorzustände und fortlaufende Sequenzen über einen Dienstneustart. Externe Prüfungen mit normaler Zertifikatsprüfung ergeben401 ohne Anmeldung,200 für die angemeldete Bereitschaftsabfrage und404 für eine unbekannte Sitzung. Die bestehende Pilot-Bereitschaftsadresse bleibt erreichbar. Der vorgeschaltete Nginx wurde nach Syntaxprüfung ohne Neustart neu geladen; Caddy und der Sprachdienst blieben unverändert.

**Build03e4a540:** SIP-Anmeldung, AEC und Touch-I2C funktionieren. Beim zweiten TLS-Kanal fehlte jedoch interner Speicher: zwei fehlgeschlagene Reservierungen, internes Minimum312Byte, DMA-fähiger freier Speicher am Fehler139Byte. Die TLS-Fehlermeldung bezeichnet eine fehlgeschlagene Speicherreservierung während der Zertifikatsprüfung; sie belegt kein ungültiges Serverzertifikat. Noch kein P100-/Sprachruf in diesem Versuch. Die Prüfsteuerung hat vor der Sprachfreigabe gestoppt und die vollständige bisherige Anwendung zurückgesichert.

Dieser Speicherbefund betrifft die neue native Fahrkorb-Firmware mit zwei TLS-Kanälen. Er lokalisiert nicht rückwirkend die früheren Fehler der ESP32-Zentrale. Der nächste Build verwendet ausschließlich die dokumentierten dynamischen TLS-TX/RX-Puffer von ESP-IDF; interner Allokationsmodus,16-KiB-Eingangs-/4-KiB-Ausgangsgrenzen, Zertifikatsprüfung und Schlüssel bleiben erhalten. Die vollständige Bereitschaft setzt nun auch einen gesunden authentifizierten Kontrollkanal voraus. **Noch kein neuer Zweistunden-Dauerlauf abgeschlossen.** Akustische AEC-Wirkung, erste Silben und Gesamtlatenz sind weiterhin nicht freigeprüft.


### Native Integration103: P100 und Sprachfreigabe nach Speicherbehebung

Der Build `69af8485071cab8ea476eb0f6fd45b173d7550fbd0d701a8e320f1a3d0e1ac09` verwendet dynamische TLS-Puffer bei unveränderter Zertifikatsprüfung und verpflichtendem SRTP. Im tatsächlichen Kurzversuch funktionierten der authentifizierte HTTPS-Kontrollkanal, P100 im ersten Versuch, der bestätigte Alarm und die Leitstellenfreigabe zur Vollduplexsprache. Während dieses Kurzfensters wurden keine fehlgeschlagenen Reservierungen, Audio-Sperrzeitüberschreitungen, abgewiesenen Empfangsframes, leeren TX-Abfragen, Codec-Schreibfehler, Player-Pufferereignisse oder I2S-Überläufe während freigegebener Sprache beobachtet. Das interne Speicherminimum betrug8332Byte; am Diagnosezeitpunkt waren44223Byte frei. Diese knappe Reserve bleibt Gegenstand der Dauerprüfung.

Die Prüfsteuerung stoppte vor dem Dauerlauf, weil die AEC-Referenz nur16–22 RMS-Einheiten erreichte und damit unter der bisherigen Testgrenze100 lag. Die bekannte Testquelle wurde tatsächlich vollständig mit1000Frames abgespielt. Ein neuer begrenzter Gegenversuch verwendet ausschließlich für diese Signalprüfung achtfach verstärkte Quellwerte ohne Clipping (RMS3538 statt442). Der unveränderte Vergleichs-Dauerlauf verwendet weiterhin die ursprüngliche Quelle mit SHA256 `a02eedf9e83e2f16ae7ea46fbdb2a5bf6fb5cf5385291c4fea4c45c957287985`. Die Testgrenze wird nicht allein zur Fortsetzung herabgesetzt; die Signalzuordnung muss belegt werden.

Nach dem Kurzversuch wurden alle8MiB der bisherigen Firmware bytegenau zurückgelesen und die unveränderte Konfiguration sowie die Bereitschaft von Fahrkorb und Pi bestätigt. [Kurzprüfung mit Rückkehrnachweis](../tmp/service_web23/sip102/board-check-native103-final10.json), [Prüfquelle und Verstärkung](../tmp/service_web23/sip102/source-gain10b-validation.json). Noch kein neuer zweistündiger Dauerlauf abgeschlossen; keine akustische Freigabe.


### Zwischenlauf103/10b: Diagnoseabbruch nach35Minuten Prüfquelle

Die verstärkte Kurzsequenz bestätigt den tatsächlichen DAC-Referenzweg: Referenz-RMS4090, zugleich Mikrofon-RMS72; der unveränderte numerische Signaltest wurde bestanden. Anschließend wurden mit normaler unveränderter Quelle **7×300s=2100s** abgeschlossen. Im achten Fenster wurde eine USB-Diagnosezeile mitten im JSON abgeschnitten. Die unmittelbar anschließende erneute Abfrage funktionierte; Sprache, Operatorfreigabe und AEC waren dabei weiterhin aktiv. Dieser Versuch wird ausdrücklich **nicht als bestandener Zweistundenlauf** gewertet.

Die sieben abgeschlossenen Quellenfenster enthalten58 fehlende RTP-Sequenznummern Richtung Hetzner, keine im vom Server ausgesendeten Strom, keine Duplikate oder Umordnung und keine Abweichung der RTP-Zeitstempel vom20-ms-Schritt je Sequenz. Beide Header-Beobachter endeten mit **null Capture-Verlusten**. Die ergänzende Aufzeichnung enthält205415 RTP-Datensätze ausschließlich mit Nutzlasttyp8; ein Wechsel zu anderen Nutzlasttypen erklärt diese Lücken nicht. Asterisks eigene Empfangsstatistik bestätigt unabhängig einzelne Paketverluste. Die genaue Trennung zwischen ESP32-Sendetreiber, Funk/AP und Internet bleibt offen. Der vollständige Empfang des vom Server ausgesendeten Stroms an der Sprechstelle ist dadurch noch nicht bewiesen.

Bis zum Abbruch: keine leeren TX-Abfragen, abgewiesenen Audio-Empfangsframes, Audio-Sperrzeitüberschreitungen, Codec-Schreibfehler, Player-Pufferereignisse, I2S-Überläufe während Sprache oder fehlgeschlagenen Reservierungen. Intern zuletzt44087Byte frei, Minimum7796Byte, größter Block31744Byte. Zwei Kontrollkanalfehler heilten durch erneuten HTTPS-Verbindungsaufbau aus, während Sprache freigegeben blieb. Eine abgewiesene veraltete Operatorzustandsnachricht betrifft den Sitzungsschutz und ist kein abgewiesenes Audiopaket.

Die Prüfsteuerung wiederholt ausschließlich lesende Diagnoseabfragen höchstens dreimal; sie übernimmt dabei Fehlerzähler unverändert und protokolliert jeden Versuch. Fünf gezielte Regressionstests bestätigen vollständige/abgeschnittene/ungültige Antworten, Mehrfachzeilen und den begrenzten Abbruch bei dauerhaftem Fehler. Ein neuer vollständiger Lauf erhält eigene Belege; die Firmware bleibt identisch. Noch keine neuen Wiederanlauf- oder Pilot-Verzögerungstests abgeschlossen; keine akustische Freigabe.

[Teilversuch und Messgrenzen](../tmp/service_web23/sip102/native103-partial10b-summary.json), [RTP-Messfenster](../tmp/service_web23/sip102/native103-window-headers10b-progress.json). Die zusätzlichen PJSIP-/RTCP-Leseabfragen folgen der [Asterisk22-CHANNEL-Dokumentation](https://docs.asterisk.org/Asterisk_22_Documentation/API_Documentation/Dialplan_Functions/CHANNEL/); deren Qualitätsschätzungen ersetzen keine akustische Messung.


### Abschluss103/104 vom22.12.2026

Der neue native Waveshare-Lauf103/10c schloss24×300s und einen540s-Einzelruf ab:64 RTP-Lücken im Hauptlauf und1 im Zusatzruf Richtung Hetzner, jeweils0 Sequenzlücken am Serverausgang; geschlossene Mitschnitte ohne Socketverluste. Der MCU-Wiederanlauf scheiterte an nicht bereiter AEC/Mikrofonverarbeitung. Die bisherige Anwendung wurde vollständig zurückgesichert und per P100 bestätigt.

Das separate4MB-/2MB-Quad-PSRAM-Ziel `fahrkorb_s3_synthetic104` ist auf dem identifizierten Mini ohne Audiohardware getestet. Über den Pi-Service-AP mit LAN-Uplink bestanden300s PCMA64-Datenlauf, P100 und MCU-Wiederanlauf. Ein Empfangsframe fehlt bereits zwischen Hetzner-Ausgang und Pi-WLAN-Ausgabe. Büro-WLAN-Erststartprobleme und der Wiederanlauffehler der echten Audio-Referenz bleiben offen. Kein zweistündiger Mini-Vergleich und keine akustische Freigabe.

Vollständige Messgrenzen, Paketzuordnung, Buildkennung und Rücksicherung: [ELENA_BETA1.md, Abschluss103/104](ELENA_BETA1.md#abschluss-103-104). Aktuelles [Mini-Testpaket und Hardwaregrenzen](../output/ELENA_Synthetic104_Mini_Diag/README.md).
