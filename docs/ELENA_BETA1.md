# ELENA Beta1 – eingefrorener Referenzstand

Copyright (c) 2026 Joerg Harzmann.

Aktueller Nachtrag vom22.12.2026: [Abschluss der nativen Versuche103/104](#abschluss-103-104). Die eingefrorene Beta1 und die nachfolgenden experimentellen Builds sind getrennte Prüfstände.

Beta1 bezeichnet die getestete Pi-3B-Zentrale mit ESP32-S3-Fahrkorb. Die vorhandenen Firmware-, Komponenten- und Buildkennungen bleiben erhalten. Die ESP32-Zentrale ist das nächste Entwicklungsziel.

Vollduplex: lokal PCM16 mit256kbit/s je Richtung, extern PCMA64k. Pi per LAN, Fahrkorb am Büro-WLAN; Pi-WLAN/Service-AP aus, Web-UI über LAN. Pufferfüllstände21/17/22 Frames, normale Rufgrenze180s.

| Test | Lokale Sequenzlücken | Pi-Mikrofon-Unterläufe | RTP-Verluste | Fahrkorb-Unterläufe |
|---|---:|---:|---:|---:|
| Pi99:7200s in24×300s |11 Audio|3|0|0|
| Pi99:540s Einzelruf |0|0|0|0|
| Pi99:300s nach Neustarts |1 Audio|0|0|0|
| Pi100:540s mit manuellem AP-Versuch |0|0|0|0|

Die Zählerfenster umfassen jeweils etwa5s Nachlauf. Zwei weitere Audio-Lücken lagen außerhalb der Pi99-Messfenster. Alle vier Pi99-Kontrollanrufe waren im ersten Versuch erfolgreich; Pi- und Fahrkorb-Software-Neustarts im Leerlauf wurden geprüft.

Bekannt offen: lokale Verluste nach erfolgreicher SDK-Übergabe, aber vor dem Pi-Socket; die größere Ankunftspause von460,514ms verursachte drei Mikrofon-Leerticks. Die genaue Trennung zwischen Fahrkorb-Treiber/Funk und AP-Weiterleitung ist ungeklärt. Der manuelle AP-Mitschnitt wurde laut Benutzer vorzeitig beendet und verworfen. Der kurze Pi100-Lauf ohne neue Lücke bedeutet keine Behebung. Akustische Gesamtlatenz und Sprachqualität sowie SPE/4G sind noch nicht freigeprüft.

Das Referenzarchiv enthält die kanonischen Firmware-/Headless-Quellen, das unveränderte offizielle Pi-Quellpaket, die drei ausgelesenen und geprüften ARM-Bibliotheken, deren öffentliche Buildquittung sowie die drei geprüften Fahrkorb-BINs. Paketinventar und vollständige SHA256-Werte stehen in manifest.json; Testzahlen in evidence/validation.json. Zugangsdaten, Laufzeitkonfigurationen, Audio-Rohdaten und private Register/Belegarchive werden nicht mitgeliefert.

## Kurzer Änderungsplan für die ESP32-Zentrale

1. **Gemeinsame Medienlogik abgleichen.** Bereits gemeinsam genutzte C++-Bausteine beibehalten; Unterschiede der Linux- und FreeRTOS-Anbindung bei RTP-Reihenfolge, Gesprächsstart/-ende, Wiederanlauf und Pufferübergabe gezielt prüfen und fehlende Korrekturen übernehmen. Pi-Beta1 bleibt die Vergleichsreferenz.
2. **SRAM begrenzen und Sprache priorisieren.** Begrenzte Audio-/Netzwerkpuffer in PSRAM, DMA-/Treiberbedarf und Taskstacks kontrolliert im internen SRAM. Keine zusätzlichen dynamischen Reservierungen im zeitkritischen Sprachpfad. Web, Simulator und Service-AP dürfen Audio/Notruf nicht verdrängen. Pi-Pufferwerte nur nach SRAM- und Latenzmessung übernehmen.
3. **Gleiche Diagnose auf ESP32 und Fahrkorb.** Erfolgreiche SDK-Übergabe, endgültige Sendefehler, fehlende/verspätete Pakete, Verwerfungsgrund und Unter-/Überläufe getrennt zählen; internes freies SRAM, größter freier Block und fehlgeschlagene Reservierungen zuordnen. Der lokale Fahrkorb-Zulauf bleibt ausdrücklich Teil der Untersuchung.
4. **Schrittweise gegen Beta1 prüfen.** Zuerst ESP32 ohne Display/Service-AP/Web, mit vergleichbarem PCM256/PCMA64-Vollduplex. Danach alle vier bestehenden Ausstattungsprofile mit SRAM im Leerlauf/Sprachbetrieb, Zweistundenläufen, Wiederanlauf und definierten Verzögerungen vergleichen. Zusätzliche Sprachlatenz messen; Firmware erst mit gültigem Artefaktbeleg übertragen. Keine unbelegte Vergrößerung von Puffern oder Funkparameteränderung.


## Nachtrag 2026-12-22 – PCMA64-Vergleich und Testzuordnung

Dieser Nachtrag dokumentiert spätere Versuche. Der oben beschriebene ursprüngliche Beta1-Referenzstand und das eingefrorene ZIP bleiben erhalten; dessen SHA256 ist weiterhin `dd8eae455f706c45175e97b59aae0d52f84cdf0050a84f0384e937d175fe63a6`.

### Zuordnung der Aufbauten

| Bezeichnung | Sprachweg | Rolle des Pi |
|---|---|---|
| **Pi98** | Fahrkorb → Hetzner-Pilotzentrale, PCMA64; vorhandene zertifikatsgeprüfte WSS-Anbindung mit SIP/RTP darin | Service-AP und LAN-Router/NAT sowie Management; keine Audio-Weiterverarbeitung in der Pi-Zentralenanwendung |
| **Pi99 / ursprüngliche Beta1** | Fahrkorb → Pi mit PCM256; Pi → Pilotzentrale mit PCMA64 | Sprachverarbeitung und Relay; Pi per LAN, Fahrkorb am Büro-AP; Service-AP aus |
| **Pi100** | Gleicher Relay-Sprachweg wie Pi99; 540-s-Einzelruf mit manuellem FRITZ!-Mitschnittversuch | Weiterhin Sprachzentrale, keine direkte Fahrkorb-Pilotverbindung |
| **Pi101** | Fahrkorb → Pi → Pilotzentrale; durchgängig PCMA64 | Relay wie Pi99, gleiche Routen und Pufferreserven; geänderter lokaler Codec |

**Die direkte Variante war Pi98, nicht Pi100.** Pi98 verwendete weiterhin das vorhandene WSS-Gateway. Ein direkter standardbasierter SIP/RTP-Zugang vom Fahrkorb zum öffentlichen Asterisk ist davon als eigener nächster Referenzversuch zu unterscheiden. Siehe [Pi98-Aufbau und Ergebnisse](PI98_DIRECT_CABIN.md), [Pi100-Zustand](../tmp/service_web23/pi100/final-state.json) und [Pi100-Sprachtest](../tmp/service_web23/pi100-ap/result.json).

### Abgeschlossener Pi101-Vergleich

Pi `Pi3-Central-0.1.9-pcma101`, Fahrkorb `0.11.28-pcma101`; lokales Protokoll3 mit 160 Byte PCMA je 20-ms-Audioframe. Büro-WLAN am Fahrkorb, LAN am Pi, Pi-Service-AP aus und Web-UI aktiv. Vollduplex und Pufferreserven21/17/22 wie bei Beta1. Der Hauptlauf enthält erneut **24 × 300 s = 7200 s kontrollierte Referenzsprache / 360000 Quellframes**; die Zählerfenster enthalten wie bei Beta1 einen kurzen Nachlauf.

| Messgröße im Zweistunden-Hauptlauf | Beta1 / Pi99 | Pi101 / PCMA64 |
|---|---:|---:|
| Lokaler Sprachpayload je Richtung | 256 kbit/s PCM16 | 64 kbit/s PCMA |
| Fehlende AUDIO-Pakete Fahrkorb → Pi | 11 | **5** |
| Fehlende Status-/Heartbeat-Pakete | 0 | **2** |
| Pi-Mikrofonpuffer leer, 20-ms-Takte | 3 | **2** |
| Pi-Mikrofonpuffer-Überläufe | 0 | **0** |
| RTP verloren / zu spät / Überlauf | 0 / 0 / 0 | **0 / 0 / 0** |
| Fahrkorb-Wiedergabepuffer leer | 0 | **0** |
| Abgewiesene lokale Pakete / ungültige Pakete | 0 / 0 | **0 / 0** |
| Endgültig abgewiesene Fahrkorb-AUDIO-Sendungen | 0 | **0** |

Alle sieben lokalen Sequenzlücken sind typisiert; keine unbekannten Pakettypen. Der Fahrkorb-Treiber nahm die betroffenen Sendungen an (Erzeugung bis finale SDK-Annahme 672–1824 µs), die Pakete fehlen vor dem Pi-Socket bereits im Pi-Netzwerkmitschnitt. Das trennt ESP32-Treiber, Funk und AP-Weiterleitung weiterhin nicht einzeln. Haupt- und Nach-Neustart-Mitschnitt sowie der serverseitige RTP-Beobachter haben keine Capture-Verluste. Die sieben aktuellen Senderbelege sind vollständig; eine zusätzliche abgelaufene Auditabfrage betrifft einen früheren abgebrochenen Versuch und ist in [der Messfensterzuordnung](../tmp/service_web23/pi101/sender-measurement-scope.json) getrennt ausgewiesen.

Der größte beobachtete Abstand zwischen empfangenen Fahrkorbpaketen beträgt **466,813 ms** im vierten Sprachfenster; dort entstanden die zwei Mikrofon-Leertakte. In diesem Abstand liegt zugleich eine Paketlücke, er ist deshalb kein reiner Jitterwert einer vollständig zugestellten Paketfolge. Der größte als lückenlos bilanziert ausgewiesene Abstand beträgt **405,054 ms**. Fehlende AUDIO-Pakete und Pufferunterläufe sind getrennte Größen; ihre Zeiten werden nicht einfach addiert. Null RTP-Sequenzlücken beweisen keine vollständigen lokalen Mikrofondaten, da der Pi daraus einen neuen RTP-Strom erzeugt.

Zusatztests: **540-s-Einzelruf ohne neue Sequenz-/RTP-Lücken oder Unter-/Überläufe**; danach tatsächlicher Pi-OS-Neustart und Fahrkorb-Neustart mit belegter neuer Boot-ID beziehungsweise zurückgesetzter Laufzeit. Der anschließende **300-s-Sprachtest blieb ebenfalls ohne neue Lücken oder Unter-/Überläufe**. Alle vier zugehörigen P100-Kontrollrufe waren im ersten Versuch erfolgreich. Ein zusätzlicher 540-s-Prüfruf vor dem neu begonnenen Hauptlauf war ebenfalls unauffällig. Die normale Rufgrenze180s und die unveränderte Fahrkorbkonfiguration wurden wiederhergestellt; beide Geräte sind rufbereit. Temporäre Pilot-Testgegenstelle und eigener Server-Beobachter sind entfernt, Übertragungs- und Archivprüfsummen geprüft; Hetzner-Anwendungsimage und Sprachmodul sind unverändert.

### Datenmenge, Verzögerung und Grenzen

Der Sprachpayload sinkt um75%; das lokale UDP-Anwendungsdatagramm von682 auf202Byte, also um70,4%. Es bleiben50Pakete/s je Richtung; IP-/WLAN-Overhead kommt hinzu. Die Pufferreserven wurden nicht vergrößert. Die nominale erste Pufferwartezeit bleibt abwärts etwa720ms (Pi plus Fahrkorb), aufwärts420ms (Pi-Mikrofonpuffer). Gemessene mittlere Aufenthaltszeiten: Pi-RTP408,867ms statt407,667ms; Fahrkorb328,657ms statt330,045ms. Das sind keine akustischen Ende-zu-Ende-Latenzen.

**Zwei vorherige Versuche brachen ab und bleiben Teil der Zuverlässigkeitsbewertung:** Der erste nach sechs vollständigen 300-s-Fenstern im siebten Ruf, mit etwa15s Pause im Internet-TCP-Datenstrom am Pi und zeitweise nicht erreichbarem SSH-Zugang zum Server. Der lokale Fahrkorbverkehr lief weiter, der Server erzeugte weiterhin RTP Richtung Gerät. Der zweite Versuch endete früh nach mindestens157 beobachteten RTP-Verlusten und einer Pilot-Trennung; am Pi wurde eine weitere TCP-Datenpause um15,8s beobachtet, diesmal endete auch der UDP-Strom der Serversitzung. Die genaue Ursache im externen Weg beziehungsweise in der Serversitzung ist damit nicht abschließend getrennt. Diese Versuche wurden separat aufbewahrt und nicht als abgeschlossener Zweistundenlauf gewertet. Eine anschließend gestartete PC-TCP-Beobachtung hatte während des vollständigen Hauptlaufs784 Stichproben ohne Nichterreichbarkeit; sie belegt nichts über die früheren Abbrüche.

Im abgeschlossenen Hauptlauf wurden weniger lokale AUDIO-Verluste gezählt als bei Beta1. Ein einzelner Vergleich unter wechselnden Büro-WLAN-Bedingungen beweist keine allgemeine Verbesserung oder Fehlerfreiheit. Fünf fehlende Sprachframes, zwei Mikrofonunterläufe und die vorherigen externen Rufabbrüche bleiben offen. Akustische Sprachqualität und Gesamtlatenz sind ohne Headset weiterhin nicht freigeprüft; kein SPE-/4G-Seriennachweis.

Der erste PCMA-Vortest deckte außerdem eine verbliebene PCM-Endianness-Umwandlung beim Pi-Pufferabruf auf. Sie wurde vor dem hier ausgewerteten Hauptlauf durch unveränderte Übergabe der160PCMA-Bytes behoben und durch einen Empfangs-/Pufferabruf-Regressionstest abgesichert. Vollständige101Linux-Tests, beide nativen Sprachkernprüfungen, die104installierten Pi-Dateien, vier Systemdateien und die fertigen Firmware-Artefakte wurden geprüft. Der abgebrochene Vortest ist separat erhalten.

Belege: [Vergleich und Detailbericht](PI101_PCMA64_BETA1.md), [Vergleichsdaten](../tmp/service_web23/pi101/comparison-beta1.json), [Paketklassifikation](../tmp/service_web23/pi101/sequence-classification.json), [Dauerlauf](../tmp/service_web23/pi101-full/summary.json), [RTP vor Asterisk](../tmp/service_web23/pi101/server-raw-rtp-summary.json), [Neustarts](../tmp/service_web23/pi101/restart-checks.json), [Abschlusszustand](../tmp/service_web23/pi101/final-state.json).

### Anschließender Prüfauftrag: standardbasierter Sprachweg

Nach Sicherung dieses Vergleichsstands wird die offizielle Espressif-VoIP-Referenz für das vorhandene ESP32-S3-Waveshare-Board geprüft. Nach Klarstellung des Benutzers umfasst der Prüfauftrag ausschließlich ESP32-S3. Betrachtet wird auch Fahrkorb → Hetzner-Asterisk direkt mit SIP/RTP, während der Pi Netzwerk und Management übernimmt. Der vorhandene Pi98-WSS-Aufbau ersetzt diesen Referenzvergleich nicht.

Zu prüfen sind Audiozeitstempel und eigene Sprachsequenznummern, zeitgerechte Wiedergabe mit begrenzter/adaptiver Reserve, G.711-PLC, interoperable Redundanz/FEC, tatsächlich wirksame WLAN-QoS sowie Verbindungs- und Notruf-Wiederanlauf. Aktuell führt ein leerer Pi-Mikrofonpuffer Nulldaten zu; eine sprachbasierte PLC ist in diesem Pfad noch nicht implementiert. Die frühere AC_VO/AC_VI-Prioritätsmessung wird berücksichtigt; höhere nominelle Funkpriorität hat nicht automatisch bessere Ergebnisse geliefert. Siehe [frühere QoS-Versuche](VOICE_ENDURANCE_POST26.md).

Maßstab sind ein praktisch geprüfter standardbasierter Sprachweg, gemessener interner SRAM-/CPU-Bedarf, Sprachverzögerung und zuverlässige Notruf-/P100-/Bedienzustände. Eine neue Kommunikationsarchitektur ist dafür ausdrücklich zulässig. SIP/RTP, PLC oder die Espressif-Referenz sind noch keine pauschale Funktionsfreigabe für diese konkrete Hardware.

### Softwareprüfung und Vorbereitung der Espressif-Referenz

Die Herstellerquellen wurden geprüft und eine isolierte Portvorbereitung für **Waveshare ESP32-S3-Touch-AMOLED-1.32,8MB Flash/8MB OPI-PSRAM** angelegt. Der grundlegende ESP32-S3-RTC-/SRTP-/Zertifikat-Bundle-Linktest sowie der vollständige offizielle Anwendungsbuild sind erfolgreich. Das eigene Audio-Boardprofil wurde vom Espressif-Generator ohne übersprungene Pin-/SoC-Prüfungen validiert. Die Anwendung ist2494624Byte groß; alle drei fertigen Flash-BINs sind mit vollständigen SHA256-Werten privat belegt. Originale, Lizenzen und der gemessene PCMA101-Rückweg bleiben gesichert.

Konkrete Anpassungen betreffen die ES8311-Versorgung und gemeinsame I2S-Anbindung,8-MB-Flash, Audio-only-Kompilierung sowie TLS-Zertifikatsprüfung/Zeitsynchronisation und verpflichtendes SRTP. Der Standard des Herstellerbeispiels enthält keine aktive AEC; adaptive Jitterbehandlung und G.711-PLC sind für dieses Board noch nicht funktional belegt. Die Protokoll-Speichertabelle darf nicht als SRAM-Bedarf einer vollständigen Notrufsprechstelle verstanden werden. P100, Notruftaster und Pi-Webverwaltung sind nicht Bestandteil des SIP-CLI-Beispiels.

Ein zweites Board ist nur eine getrennte Test-/Rückfallsprechstelle. Der Benutzer hat den Firmwarewechsel der vorhandenen Sprechstelle für den Versuch freigegeben. Für den direkten Hetzner-Test wurde inzwischen ein separater authentifizierter SIP/TLS-/SRTP-Testzugang vorbereitet und serverintern mit Zertifikatsprüfung bestätigt. TCP15084 ist von PC und Pi jedoch noch nicht erreichbar; ein verlustfreier Server-Hostmitschnitt sah bei den Versuchen keine entsprechenden Pakete. Die nötige Netzfreigabe beziehungsweise administrativer Zugang ist angefragt. Der bisherige WSS-Zugang und seine RTP-Messungen sind davon zu unterscheiden. Vor einem Flash sind Rufruhe, aktuelle vollständige Sicherung und reguläre Artefakt-/Rückleseprüfungen erforderlich. Ein reiner SIP-Test ersetzt noch keinen P100-/Notrufnachweis.

Details, Pinbelegung, reproduzierbare Vorbereitung, Standardverfahren wie adaptive Reserve/PLC, RED/Opus-FEC, Vergleichskriterien und jeweils belegte beziehungsweise offene Eigenschaften stehen im [Prüfbericht zur Waveshare-VoIP-Referenz](VOIP_REFERENCE102_WAVESHARE.md). Ein neuer Zweistunden-Hardwaretest wurde damit noch nicht behauptet.

Zwei Referenzbuilds wurden auf der vorhandenen Sprechstelle tatsächlich gestartet und zurückgelesen. Büro-WLAN und SNTP funktionieren; die native SIP-Anmeldung läuft in einen Verbindungs-Timeout. Zwei Meldungen zur Mono-Kanalordnungsabfrage wurden auf die Standard-I2S-/Codec-API-Zuordnung zurückgeführt und durch die passende Zwei-Slot-TDM/Philips-Anbindung behoben. Der korrigierte Build `7e631fe86e8d2b0827e305cc00c74a0855226ee5182aad11964676b4aa3d0b2e` meldet auf dem Board korrekt einen Mikrofonkanal (`M`,1); die beiden Abfragefehler bleiben aus.

**Beide Versuche endeten mit bytegenauer Wiederherstellung des jeweils vollständig gesicherten8-MiB-Flashstands und unveränderter Konfiguration. Die bisherige Fahrkorb-/Pi-Lösung ist wieder rufbereit. Nach jeder Rückkehr war ein echter P100-Kontrollruf im ersten Versuch erfolgreich.** Der korrigierte Referenzstand hatte nach Medien-/SIP-Initialisierung118679Byte internen SRAM frei, größter Block73728Byte, bisheriges Minimum81856Byte und8260540Byte freien PSRAM. Das ist noch keine Sprachlastmessung: kein angemeldeter nativer SIP-/SRTP-Sprachruf, keine AEC-/P100-/Webintegration in der Referenz. Die alten Übertragungslücken und die zusätzliche Sprachverzögerung sind damit noch nicht freigeprüft. Der Testzugang bleibt vorbereitet; der externe TCP15084-Zugang ist weiterhin zu klären. Der [Detailbericht](VOIP_REFERENCE102_WAVESHARE.md) enthält beide Boardbelege, Rückkehr-/P100-Nachweise und die konkreten nächsten Vergleichskriterien.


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

### Native Integration103/10c und vorbereitetes Mini-Netzwerkprofil104

Der neue Hauptlauf mit unverändertem Build `69af8485071cab8ea476eb0f6fd45b173d7550fbd0d701a8e320f1a3d0e1ac09` hat 24 Vergleichsfenster zu je300s abgeschlossen: insgesamt7200s Testquelle und360000 vollständig gesendete Quellframes. Auch der zusätzliche540s-Einzelruf mit27000Quellframes wurde abgeschlossen. Vorläufig fehlen im Hauptlauf64 RTP-Sequenznummern Richtung Fahrkorb→Hetzner; Richtung Hetzner→Fahrkorb wurden am Serverausgang keine Sequenzlücken erfasst. Der endgültige Mitschnittverlustzähler ist bei diesem Zwischenstand noch nicht abgeschlossen. Ein Serverausgangsmitschnitt beweist keine vollständige Ankunft am Fahrkorb.

Im Hauptlauf meldeten die vorhandenen Diagnosepunkte keine fehlgeschlagenen Reservierungen, leeren TX-Abfragen, abgewiesenen Audioframes, Audio-Sperrzeitüberschreitungen, Mikrofon-I2S-Überläufe während Sprache, Codec-Schreibfehler oder Player-Pufferereignisse. Internes Speicherminimum7796Byte, freier Speicher bei den letzten Stichproben rund44kB. Zwei HTTPS-Kontrollkanalfehler heilten bei weiter freigegebener Sprache aus. Diese Zähler sind kein akustischer Nachweis für lückenfreie Wiedergabe.

**Der anschließende Fahrkorb-Wiederanlauf ist fehlgeschlagen.** Nach dem echten MCU-Neustart registrierte sich SIP erneut; die AEC meldete jedoch `ready:0`, `chunks:0`, und die vollständige Bereitschaft wurde innerhalb der120s-Prüffrist nicht erreicht. Die Prüfsteuerung brach ab und leitete die vollständige Wiederherstellung der bisherigen Anwendung ein. Die nachfolgenden Pi-Neustart-, aktiven Alarm-Wiederanlauf- und gezielten Verzögerungsfälle wurden in diesem Versuch deshalb nicht ausgeführt. Der bestandene Hauptlauf ersetzt diesen fehlgeschlagenen Wiederanlauftest nicht; noch keine Freigabe der nativen Referenz als Sprechstellenersatz.

Für den getrennten Versuch ohne Audiocontroller wurde das zusätzliche diymore-Mini an COM10 als ESP32-S3 Rev0.2 mit tatsächlich4MB Flash und2MB PSRAM identifiziert. Die vorhandene Waveshare-Sprechstelle an COM4 wurde für diese Erkennung nicht verändert. Eine vollständige4-MiB-Originalsicherung liegt ausschließlich privat vor. Der neue offizielle Zielbuild `fahrkorb_s3_synthetic104` trägt die Kennung `0e53aaf66691566ef5eb92e83c9725ea8f55b54abe6586bb4d135e1b55426136`; fertige BINs und Herkunftsbelege wurden vor Übertragung geprüft.

Profil104 erzeugt160 PCMA-Bytes je20ms und empfängt/discardiert Audio ohne I2S, Mikrofon, Lautsprecher, AEC oder Touch. SIP/TLS, verpflichtendes SRTP, P100 und die authentifizierte Leitstellenfreigabe bleiben erhalten. Gemeinsames4MB-Profil ohne PSRAM für Mini und Waveshare; dadurch ist dies kein isolierter AEC-Leistungsvergleich. Softwareprüfungen der Quelle, Zeitbasis, Empfangszählung und unveränderter UDP-API-Ergebnisse bestanden. Die UDP-Beobachtung muss beim tatsächlichen Netzwerktest zuerst messbare Pakete nachweisen; bloße Nullfehler ohne nachgewiesene Beobachtung reichen nicht.

Die Firmware wurde auf das Mini geschrieben und anschließend mit Loader-Version1 vollständig in128-KiB-Blöcken rückgelesen: alle drei BINs stimmen bytegenau und per SHA256 mit dem geprüften Build überein; der ursprüngliche NVS-Bereich blieb unverändert. Die erste große Rückleseprüfung und eine Wiederholung mit Loader-Version2 scheiterten im USB-Leseweg an derselben Flashstelle. Diese Fehlversuche bleiben dokumentiert; die erfolgreiche Wiederholung ersetzt deren Protokolle nicht. Das Mini blieb nach der Prüfung im Download-Modus, ohne WLAN-Anmeldung oder Anwendungstart. Die bisherige Waveshare-Firmware wurde nach Versuch103/10c vollständig8MiB zurückgelesen und bestätigt; der anschließende echte P100-Kontrollruf war im ersten Versuch erfolgreich. Der synthetische Vergleich beginnt auf derselben Waveshare, anschließend folgt das Mini; dieselbe Referenz102-Pilotkennung wird ausschließlich nacheinander benutzt. Noch kein Mini-Sprach-/Netzwerk-Dauerergebnis und keine akustische Aussage aus Profil104.

[Profil104 und Messgrenzen](../firmware/scripts/voip_synthetic104/README.md).

**Nachtrag Profil104, Hardware-Vorprüfung:** Der gemeinsame Build0e53aaf66691 ohne PSRAM bestand auf der Waveshare SIP-Anmeldung und einen P100-Kontrollruf im ersten Versuch. Der folgende Alarm erreichte jedoch keine Sprachfreigabe. Die Diagnose zeigte1857 fehlgeschlagene Reservierungen, internes Minimum340Byte, zuletzt2080Byte frei und größter Block832Byte. Es kam daher zu keinem fünfminütigen Messfenster; dieser Versuch ist kein WLAN-Verlustvergleich. Das Weglassen von Audiohardware spart hier nicht automatisch genügend internen Speicher, weil auch die bisherige Entlastung durch PSRAM entfiel. Der Test wurde abgebrochen, die vollständige Rücksicherung eingeleitet und das lokale BIN-Paket ausdrücklich als zurückgezogen markiert. Der fehlgeschlagene Beleg bleibt erhalten.

Das Mini-Profil wird deshalb auf seinen tatsächlich vorhandenen2-MB-Quad-PSRAM angepasst, einschließlich externem Stack des HTTPS-Kontrollkanals. Dieser Build darf nicht auf die Waveshare mit Octal-PSRAM übertragen werden. Der frühere Plan eines identischen Binärprofils für beide Boards ist damit verworfen; für einen vollständigen Vergleich auf derselben Waveshare wird ein eigenes kompatibles Speicherprofil benötigt. Zusätzlich berücksichtigt die Empfangsdiagnose nun auch den bereits beim RTP-Versand identifizierten UDP-Socket: bei nicht verbundenen UDP-Sockets und einer Empfangs-API ohne Quelladresse genügt eine alleinige `getpeername`-Prüfung nicht. Die Hostprüfung dieses Falls sowie der unveränderten API-Rückgabewerte und Fehlercodes bestand. Eine tatsächlich wirksame RX-Beobachtung muss auf Hardware noch nachgewiesen werden.

<a id="abschluss-103-104"></a>

### Abschluss103/104 am22.12.2026: Audio-Referenz und synthetisches Mini-Profil

| Prüfstand | Tatsächlich abgeschlossene Prüfung | Ergebnis |
|---|---|---|
| Native103/10c, Waveshare mit Audio/AEC, Büro-AP, direkt Hetzner |24×300s=7200s,360000 vollständig gesendete Quellframes|64 fehlende RTP-Sequenznummern am Hetzner-Eingang;0 Sequenzlücken am Serverausgang. Der nachfolgende MCU-Wiederanlauf scheiterte mit AEC `ready:0/chunks:0`.|
| Derselbe native Build, zusätzlicher Einzelruf |540s,27000 Quellframes|1 weitere RTP-Sequenzlücke Richtung Hetzner,0 am Serverausgang; separat vom Zweistunden-Hauptlauf.|
| Synthetic104 Mini, Büro-AP |Erststart sowie180s automatische Vorbereitung nach Provisionierung|WLAN-Anmeldung und DHCP gelingen zeitweise; wiederholte Trennungen und ausbleibende Zeit-/TLS-Bereitschaft. Kein SIP-/Sprachmessfenster; deshalb keine Aussage „0 RTP-Verluste“.|
| Synthetic104 Mini, Pi-Service-AP mit LAN-Uplink; Pi routet ausschließlich |300s Quelle mit15000 Frames, P100 davor/danach, echter MCU-Neustart und P100 danach|Alle drei Kontrollrufe im ersten Versuch erfolgreich; automatischer Wiederanlauf bestanden. Eine abwärts fehlende RTP-Sequenznummer; keine beobachteten aufwärtigen Sequenzlücken.|

Für103/10c sind beide Serverbeobachter geschlossen und melden **0 Mitschnittverluste**. Die64 Hauptlauf-Lücken sind damit keine Verluste der Aufzeichnungswarteschlange. Im Hauptlauf blieben die erfassten Reservierungs-, Audio-Sperrzeit-, Codec-Schreib-, Empfangsablehnungs- und sprachaktiven ADC-Überlaufzähler bei0. Ein lückenloser Serverausgang beweist allein keine vollständige Ankunft am Fahrkorb. Der fehlgeschlagene Wiederanlauf bleibt ein offener Fehler dieser experimentellen Audio-Referenz. Pi-Neustart, aktiver Alarm-Neustart und die geplanten100/250/600ms-Verzögerungsfälle wurden nach diesem Abbruch nicht ausgeführt.

Das aktuelle Mini-Ziel `fahrkorb_s3_synthetic104` verwendet4MB Flash und den tatsächlich vorhandenen2-MB-Quad-PSRAM. Build **`bd47e9fa2647a7b219029236e78369ddfa6cff6cb62d4f64c962fde576ce452e`** enthält synthetische PCMA64-Erzeugung/Annahme, SIP/TLS, verpflichtendes SRTP, P100 und die authentifizierte Leitstellenfreigabe. Audiohardware, AEC, Touch und weitere Boardperipherie werden nicht gestartet. Es ist kein vollständiger Notruf-Sprechstellenersatz und kein Octal-PSRAM-Build für die Waveshare.

Die Vorbereitung korrigierte drei getrennte Fehlerquellen: Der zurückgezogene gemeinsame Build ohne PSRAM hatte echte Speicherfehler. Der USB-Watchdog-Reset des Mini meldet sich unter Windows vorübergehend ab; die Prüfsteuerung wartet jetzt die Neuanmeldung ab und überprüft anschließend die tatsächliche Firmwareantwort. Ein einmaliger15s-Zeitabfragefehler beendet außerdem nicht mehr unmittelbar die automatische Erstvorbereitung: Das private Profil wird zuerst gespeichert, anschließend wird die vorhandene Wiederanlaufsteuerung bis zur echten Bereitschaft beobachtet. **Zeit-, Zertifikats-, Authentifizierungs- und SRTP-Prüfungen bleiben aktiv.** Auf dem Büro-AP reichte auch dieser180s-Versuch nicht aus; über den Pi-AP gelang die Bereitschaft mit einer Anmeldung, einer IP-Vergabe und zunächst keiner Trennung.

Die neue WLAN-Diagnose erfasste am Büro-AP unter anderem Trennungsgründe34 (`MISSING_ACKS`),4 und2, bei Stichproben um−48dBm. Das lokalisiert noch keine einzelne Ursache zwischen Funkhardware, Treiber und Büro-AP. Ein NTP-Gegentest des PCs erhielt zwei Antworten von einem über `pool.ntp.org` ausgewählten Server. Die unterschiedlichen AP-/Kanal-/Routingbedingungen verhindern eine isolierte Zuordnung zum Büro-AP oder zum Mini-Board.

**Einzelpaket im Mini-Kurzlauf lokalisiert:** Im vollständigen zugehörigen Alarmruf wurden aufwärts16452 RTP-Pakete sowohl an Pi-`wlan0` als auch bei Hetzner beobachtet. Abwärts stehen16418 Serverpakete16417 Pi-WLAN-Ausgabepaketen gegenüber. Es fehlt genau SSRC993553378, Sequenz33932, RTP-Zeitstempel1460800,182 RTP/SRTP-Bytes; der Zeitpunkt liegt innerhalb der300s-Quellsequenz. Der Mini meldet dazu genau einen Empfangs-Sequenzsprung, ohne spätere Umordnung oder Duplikate. Beide Kopfdatenbeobachter melden **0 Socket-Mitschnittverluste**; die Zuordnung verwendet Sequenz/SSRC/Zeitstempel und ist unabhängig von einem Uhrversatz zwischen Pi und Server.

Für dieses Paket liegt die Fehlstelle zwischen dem Hetzner-Ausgangsmitschnitt und dem auf die Mini-MAC gefilterten Pi-WLAN-Ausgangsmitschnitt. Dieses Messsegment umfasst auch Hetzner-Hostnetz/NAT, Internet, Büro-Router/LAN sowie Pi-Weiterleitung/Sendewarteschlange. Es ist nicht allein dem Internet zuzuordnen. Ein gleichzeitiger Mitschnitt auf Pi-`eth0` fehlt für die weitere Trennung. Die Mini-Audiohardware und eine Audioverarbeitung auf dem Pi sind bei diesem Test nicht beteiligt; der fehlende Frame entstand bereits vor dem Mini-Socketempfang.

Im300s-Mini-Lauf: **0 fehlgeschlagene Reservierungen,0 UDP-Sendefehler,0 verpasste Quell-Zeitschlitze,0 ungültige Audioframes**. Der kleinste gemeldete interne Heap seit Boot betrug64168Byte; die kleinste freie Stichprobe während des Sprachdatenlaufs103571Byte. Die RX-Beobachtung ist tatsächlich aktiv und zählt Pakete vor der normalen SDK-Authentifizierung; die SDK-Annahme zählt die empfangenen160-Byte-Frames separat. Der größte gemeldete Abstand zwischen Empfangscallbacks betrug106336µs. Das ist keine Messung akustischer Stille oder zusätzlicher Sprachlaufzeit. Audio-Unter-/Überläufe und Wiedergabequalität sind bei einem Profil ohne Audiocontroller nicht anwendbar.

Der Mini-Lauf ist ein **fünfminütiger Funktionstest**, kein Zweistunden-Dauervergleich gegen Pi101 oder103/10c. Insbesondere unterscheiden sich Board, Audioverarbeitung und AP-Pfad. Keine neue akustische oder produktive Freigabe.

Nach den Versuchen: vollständiger Mini-Originalflash4MiB zurückgesichert und rückgelesen, Mini im Download-Modus; bisherige Waveshare-Firmware `0.11.28-pcma101` zuvor vollständig8MiB zurückgesichert und verifiziert; Pi-Service-AP wieder aus, WLAN wieder abgeschaltet, ursprüngliche automatische WLAN-Einstellung und LAN-Standardroute erhalten. Der abschließende Kontrollruf über die bisherige Pi-/Fahrkorb-Lösung war im ersten Versuch erfolgreich; keine offenen Pilot-Sprachsitzungen. Die eingefrorene Beta1-ZIP bleibt unverändert.

[Native Hauptlauf-Kopfdaten](../tmp/service_web23/sip102/native103-window-headers10c-main-final.json), [Mini-Zweipunktvergleich](../tmp/service_web23/synthetic104/mini-bench06-header-comparison.json), [Mini-Prüfablauf und Rücksicherung](../tmp/service_web23/synthetic104/mini-bench06.json), [abschließender P100-Kontrollruf](../tmp/service_web23/sip102/restored-p100-synthetic104-final.json), [Mini-Testpaket](../output/ELENA_Synthetic104_Mini_Diag/README.md).

## Mini105: Pi101-Vergleich wegen instabilem Büro-WLAN gestoppt

Am 22.12.2026 wurde ein separates Mini-Profil für den Weg **Mini → Büro-WLAN → unveränderte Pi101-Sprachzentrale → LAN/Internet → Hetzner** vorbereitet: durchgängig PCMA64, lokales Protokoll 3, Reserven 21/17/22, Pi-WLAN und Service-AP aus. Der synthetische Generator ersetzt ausschließlich die fehlende Mini-Audiohardware; keine echte AEC oder akustische Wiedergabe wird behauptet.

Der Mini verlor die WLAN-Verbindung bereits vor dem Sprachtest. Im letzten Start wurden Grund **34 (Missing ACKs)** und nach erneuter Anmeldung Grund **6 (Class-2-Frame im nicht authentifizierten Stationszustand)** protokolliert. Die vorgeschaltete Stabilitätsprüfung wurde gemäß Benutzeranweisung abgebrochen: **kein zweistündiger Mini-Sprachlauf, keine vergleichbaren Sprach-Wiederanlauftests, keine neuen bewertbaren RTP-/Wiedergabelückenwerte**. Im letzten Status: 0 angeforderte AUDIO-Pakete, 0 verpasste synthetische Quell-Zeitschlitze, 218948 Byte internes SRAM frei. Die genaue Trennung zwischen Mini-Treiber/Hardware, Funk und Büro-AP bleibt offen.

Der zwischenzeitlich erfolgreiche P100-Kontrollruf bestätigt lediglich den Pi-/Hetzner-Kontrollweg; die Mini-Sprechstelle war dabei bereits wieder offline. Der vorab korrigierte USB-Konfigurationspuffer und die gesondert erhaltenen Vorprüfungen werden im [Mini105-Prüfbericht](MINI105_PI101_COMPARISON.md) erläutert. Ein Rangvergleich mit dem abgeschlossenen Pi101-Dauerlauf ist damit nicht zulässig. Die zusätzliche Testinfrastruktur ist abgeschaltet. Mini-Originalflash vollständig 4 MiB wiederhergestellt und rückgelesen, Mini im Download-Modus; unveränderten Waveshare-Flash vollständig 8 MiB rückgelesen und Pi101-BINs bestätigt. Waveshare mit bereiter AEC, ursprüngliche Pi-Konfiguration und 104 unveränderte Pi-Anwendungsdateien geprüft, LAN aktiv und Pi-WLAN/Service-AP aus. Der [abschließende normale P100-Kontrollruf](../tmp/service_web23/mini105/restored-p100-check.json) war im ersten Versuch erfolgreich; keine offenen Pilot-Sprachsitzungen. Kein weiterer Mini-Test ohne neuen Auftrag.


## Pi107: Audiozeitachse und Sprach-PLC — Pi107b abgeschlossen

Pi101 wurde um eigene Audioframe-Nummern/Sample-Zeitstempel und Sprach-PLC erweitert. Der geprüfte Stand heißt **Pi107**, der vollständige Wiederholungslauf **Pi107b**. Durchgängig PCMA64, Reserven 21/17/22, Waveshare über Büro-WLAN zum Pi, Pi über LAN/Internet zur Hetzner-Pilotzentrale; Web-UI aktiv und Pi-WLAN/Service-AP aus.

Am 22.12.2026 abgeschlossen: **24 × 300 s = 7200 s mit 360000 Referenzframes**, 30 s Vortest, 540 s Einzelruf, tatsächlicher Pi-OS-/Fahrkorb-MCU-Neustart im Leerlauf und 300 s Sprache danach. **Vier P100-Kontrollrufe jeweils im ersten Versuch erfolgreich.**

| Messgröße im Zweistundenvergleich | Pi101 | Pi107b |
|---|---:|---:|
| Fehlende AUDIO-Datagramme Fahrkorb→Pi im Referenzabschnitt |5|6|
| PLC-Ersatzplätze am Pi / vollständig nullwertiges PCM |keine Sprach-PLC|11/1|
| Fehlende Wiedergabezeitplätze am Fahrkorb / vollständig nullwertiger PLC-Ersatz |nicht zeitlich aufgelöst erfasst|2/0|
| Erfasste Audio-/Pufferüberläufe |0|0|
| Externe RTP-Sequenzverluste |0|0|

Die elf Fehlzeitplätze am Pi enthalten sieben nicht angekommene AUDIO-Datagramme (eins davon im Rufvorlauf außerhalb des eigentlichen Referenzabschnitts) und vier verspätete Frames. Späte Frames sind darin bereits enthalten. Ein vollständig nullwertiger 20-ms-Ersatzframe bleibt. Die beiden Fehlplätze am Fahrkorb wurden mit nicht vollständig nullwertigem PLC-Ersatz behandelt. Pi101-FIFO-Leertakte und neue zeitlich zugeordnete Fehlplätze haben unterschiedliche Bedeutung und dürfen nicht direkt als Qualitätsverschlechterung verglichen werden. Eine bessere Funkübertragung oder hörbare Verbesserung ist damit nicht nachgewiesen; Verlustplatzierung und digitale PLC-Überbrückung sind belegt.

Zusatzruf: 1 fehlendes AUDIO-Datagramm mit PLC-Ersatz, 1 fehlender HEARTBEAT. Nach Neustarts: 2 verspätete Frames, beide mit nicht vollständig nullwertigem PLC-Ersatz; keine Paketnummernlücken. Keine zusätzliche feste Pufferreserve, tatsächlich 0 ms Zeitachsenverschiebung. Gemessene mittlere abwärtige Pufferaufenthaltszeit 737,5 ms, praktisch wie Pi101; keine akustische Gesamtlatenzmessung.

Fremdes WLAN/Internet separat: Alle fehlenden lokal zugeordneten Pakete wurden vom SDK angenommen und fehlen schon vor dem Pi-Socket; Treiber/Funk/AP/LAN bleiben gegeneinander offen. Extern vor Asterisk 0 Sequenzverluste beidseitig, größter Ankunftsabstand 136,6 ms aufwärts und 47,6 ms abwärts. Das externe Segment enthält unsere Endpunkte und ist kein exklusiver Providerfehlernachweis. Keine erfassten eigenen Sender-/Empfangsqueuefehler, verpassten Medientakte oder Audiohardwarefehler.135 generische NIC-rx_dropped-Zuwächse im weiteren Nachlauf-/Neustart-Beobachtungsbereich sind separat dokumentiert; während der abgetasteten Sprachfenster 0 Zuwachs, keine Zuordnung dieser generischen Zähler zu Sprachverlusten.

Installiert bleibt das geprüfte Paar `0.11.30-timeline107` / `Pi3-Central-0.2.1-timeline107`, Protokoll 4. 112 Pi-Dateien, drei native Identitäten und die tatsächlich übertragenen Firmware-BINs geprüft. Originale Fahrkorb-Konfiguration erhalten, Rufdauer wieder 180 s, AEC bereit, keine offenen Sitzungen, eigene Testprozesse beendet. Der erste Pi107-Lauf wurde nach 3600 s wegen ausgebliebener USB-Diagnoseantwort zurückgesichert; er zählt nicht zur vollständigen 7200-s-Qualifikation. Der ältere Pi106-Vorlauf wurde wegen zu alter akzeptierter Rückstände korrigiert und bleibt separat archiviert. Im vollständigen Pi107b-Lauf 0 USB-Diagnosefehler.

[Ausführlicher Änderungs- und Prüfbericht mit Rohbelegen](PI107_AUDIO_TIMELINE_PLC.md). Die eingefrorene Beta1 und die bisherigen Pi101-Belege bleiben unverändert. **Keine neue akustische oder produktive Freigabe.**

## Nachtrag: Mini-Board ersetzt (Benutzerangabe, 22.12.2026)

Das bisher verwendete Mini-Board war laut Benutzer defekt und ist ausgetauscht. Seine archivierten WLAN-Abbrueche sind daher kein allgemeiner Nachweis gegen ESP32-S3, Mini-Boards, Firmware oder Buero-AP. Das Ersatzboard ist als neues USB-Geraet erkannt; ein erneuter Mini-Sprachvergleich liegt noch nicht vor. Der parallel laufende Waveshare-/Pi107-Sprachtest wird dafuer nicht unterbrochen. Siehe [Mini105-Pruefbericht](MINI105_PI101_COMPARISON.md).



## Pi107c: Ersatz-Mini gegen Pi107b, 23.12.2026

Pi107c ist abgeschlossen: Ersatz-Mini ueber Buero-WLAN, unveraenderte Pi107-Zentrale ueber LAN zur Hetzner-Pilotzentrale, PCMA64/Protokoll4/Reserven21-17-22 wie Pi107b. Hauptlauf24x300s=7200s/360000vollstaendige Referenzframes; zusaetzlich540s, echte Pi-OS-/Mini-Neustarts und300s, alle vier P100-Kontrollrufe im ersten Versuch erfolgreich.

Hauptlauf: extern0RTP-Verluste/zu spaet/Ueberlauf, Mini-Empfang0fehlende Software-Wiedergabeframes; lokal amPi28fehlende Zeittakte/5verspaetete Frames/28PLC, davon eine Zeitachsen-Nachfuehrung8Frames=160ms. Rohmitschnitt15fehlendeAUDIO+1HEARTBEAT nach bestaetigter SDK-Annahme. VergleichPi107b:11fehlende Zeittakte/4zu spaet/2fehlende Fahrkorb-Wiedergabeframes; sechs AUDIO-Luecken innerhalb der Headerfenster und ein weiteres AUDIO-Randereignis separat.20voruebergehende Mini-Sendeablehnungen(ENOMEM) wurden fuer einen Sendeauftrag nach maximal47,405ms aufgefangen;0endgueltige Sendefehler.

Ersatz-Mini0WLAN-Trennungen/0Quell-Taktaussetzer, aber schwaecherer gemessener Empfangspegel als Waveshare. Aufwaerts in diesem Aufbau keine Verbesserung gegen Pi107b; Empfang im synthetischen Softwaretest unauffaellig. Keine echte AEC-/Akustikmessung mit Mini und keine allgemeine Fehlerzuweisung an AP, Pi oder ESP32-Plattform. Original-Mini4MiB ROM und Original-Waveshare8MiB wiederhergestellt/geprueft; Pi107 unveraendert/LAN/APaus, normaler Abschluss-P100 im ersten Versuch erfolgreich, eigene Beobachter beendet. [Vollstaendiger Vergleich und Grenzen](PI107C_MINI_COMPARISON.md).


## Pi107d: Mini mit W5500, gestartet

24.12.2026: Ersatz-Mini mit W5500 ueber LAN zum unveraenderten Pi107 und weiter ueber LAN/Internet zur Hetzner-Pilotzentrale. WLAN/AP aus, PCMA64/Protokoll4/Reserven21-17-22 wie Pi107c. Ethernet-Link100Mbit/s Vollduplex und60s Stabilitaet bestaetigt; Sprachpruefung gestartet, noch kein Dauerlaufergebnis. [Pruefplan und Messgrenzen](PI107D_TESTPLAN.md).


## Pi107d: erster Versuch beendet, Teilbefund

24.12.2026: Nach6x300s=1800s unerwartetes Gespraechsende im siebten Ruf; kein bestandener Zweistunden-/Wiederanlaufnachweis. In den sechs vollstaendigen Fenstern0UDP-/RTP-Sequenzluecken,0verspaetete Frames,0Mini-Wiedergabefehler, aber47fehlende Audio-Zeittakte amPi. Diese passen jeFenster exakt zu47amMini verpassten Erzeugungstakten, also vor dem Versand. Original-Mini/Pi rueckgesichert/geprueft, eigene Beobachter/Gegenstelle beendet. Getrennte SPI-/Quelltakt-DiagnosePi107dx anschliessend gestartet. [Befund und vergleichbare30-Minuten-Werte](PI107D_ETHERNET_COMPARISON.md).


## Pi107d: Quelltaktursache im SPI-Gegenversuch

Pi107dx: kontrollierte Folge1/4/8/1/4MHz mit je300s abgeschlossen. Aussetzer bei1MHz durch Rueckschaltung reproduziert; bei4/8MHz keine verpassten Quelltakte oder Software-Wiedergabeluecken in900s. Gemessen: lokale Aufwach-/Schedulingverzoegerung vor Audiopaket-Erzeugung, keine durch groessere Puffer kaschierte Loesung. Codec/Protokoll/Puffer/Prioritaet unveraendert.4MHz fuer erneuten DauerlaufPi107d2 vorgesehen. Der urspruengliche Gespraechsabbruch bleibt separat offen; noch keine behauptete Zweistunden-/Wiederanlauf- oder Akustikfreigabe. [Diagnose und Zahlen](PI107D_ETHERNET_COMPARISON.md).


## Pi107d2: Wiederholung mit4MHz gestartet

Nach bestaetigtem SPI-Hin-/Rueckversuch ist der erneute Dauerlauf mit4MHz gestartet. Gleicher Pi/Hetzner-Weg, PCMA64/Protokoll4/Reserven21-17-22/Prioritaet5. Geplant7200s in24Rufen sowie540s, echte Pi-/Mini-Neustarts und300s. Noch kein Abschluss- oder Wiederanlaufnachweis. [Pruefplan und Status](PI107D2_TESTPLAN.md).


## Pi107d: Abbruchpfad an lokaler Wiederanmeldung eingegrenzt

Abgebrochener siebter Ruf:2,813s Sendepause Mini->Pi,46fehlende lokale Sequenznummern passend zu46endgueltigen Sendefehlern,96Mic-Queueverluste. Anschliessend HELLO mit neuer Transport-Bootkennung trotz durchgehender MCU-Laufzeit. Pi setzt Peerbereitschaft zurueck; laufender Ruf endet rund279ms danach. Unmittelbarer Abbruchpfad lokal eingegrenzt. Exakter Link-/IP-/SPI-/elektrischer Ausloeser der Netzwerk-Neuinitialisierung bleibt offen. Diese Fehler des abgebrochenen Rufes sind getrennt von den sechs erfolgreichen Fenstern zu werten. [Befund und Belege](PI107D_ETHERNET_COMPARISON.md).


## Pi107d2: Messskript-Unterbrechung und vollstaendiger Neulauf

Pi107d2 wurde nach16vollstaendigen300-s-Fenstern=4800s durch eine lokale Windows-Dateizugriffskollision beim Statusdateiaustausch gestoppt. Kein Prueflings-Gespraechsabbruch. Teilbefund:0Quelltaktluecken/0fehlende Audio-Zeittakte amPi/1Mini-Software-Wiedergabeluecke/0externeRTP-Verluste. Ruecksicherung und Beendigung eigener Beobachter/Gegenstelle bestaetigt. Koordinierter Windows-Lese-/Schreibmutex und begrenzte Wiederholungen implementiert; paralleler100-Generationen-Test bestanden. Vollstaendiger neuer7200-s-Lauf internPi107d2b gestartet, identische Firmware/SPI4MHz/Codec/Puffer; Ergebnisse bleiben getrennt. Noch kein bestandener Zweistunden-/Wiederanlaufnachweis.


## Pi107d2b: Mini mit W5500, Ergebnis

Dauerlauf und Wiederanlauftests abgeschlossen; Ergebnisse, Vergleich zu Pi107b/Pi107c und Messgrenzen: [Pi107d2b Ethernet-Vergleich](PI107D2B_ETHERNET_COMPARISON.md). Original-Mini gesichert/wiederhergestellt; Pi unveraendert. Kein akustischer Test.


## Pi107d2: vollstaendiger Neulauf und Wiederanlaeufe abgeschlossen

24.12.2026: Vollstaendiger Neulauf internPi107d2b mit W5500SPI4MHz:24x300s=7200s/360000Referenzframes,540s Einzelruf, echte Pi-OS-/Mini-Neustarts und300s Nachlauf abgeschlossen. Alle vierP100-Kontrollrufe ersterVersuch. Alle Phasen0Quelltaktluecken/0Pi-Audiofehlframes/0Mini-Software-Wiedergabefehler/0RTP-Verluste/zu spaet/Ueberlauf. Puffer21-17-22 unveraendert, keine zusaetzliche Zeitachsen-Nachfuehrung. Vergleich HauptlaufPi107b/Pi107c/Pi107d2: lokale Fehlzeittakte11/28/0, verspaetete Frames4/5/0, Fahrkorb-/Software-Wiedergabefehler2/0/0.

1SDK-AUDIO-Sendefehlerrueckmeldung errno-1 im Neulauf; alle732Datagramme des Fehlerintervalls amPi nachgewiesen, kein Paketverlust daraus. Vorheriger80-Minuten-Versuch mit1Mini-Fehlframe bleibt separat erhalten; Dateisperrenfehler des Messskripts korrigiert und kompletterLauf neu begonnen. Frueherer1MHz-Abbruch lokal an Transport-Neuanmeldung eingegrenzt; exakter physischer/Treiber-/IP-Ausloeser offen. Im4MHz-Neulauf keine Wiederanmeldung oder Hetzner-Neuverbindung im Hauptlauf. Original-Mini/Pi rueckgesichert/geprueft, Pilot idle und eigenerPeerprozess beendet. Keine akustische/Mini-AEC-Abnahme. [Abschlussbericht und Grenzen](PI107D2_ETHERNET_COMPARISON.md).


## Pi107e: SDK-Sendefehler nachgestellt; erster Linkausloeser weiter offen

Getrennte W5500-Diagnose abgeschlossen: SPI4MHz300s ohne Quell-/Pi-/Mini-/RTP-Fehlframes. Einmalige markierte RTOS-Pause: SDK-TX-Budget200us ueberschritten (986us), ESP_FAIL/errno-1 trotz nachgewiesener Zustellung genau des AUDIO-Pakets20385 amPi; keine Audiofehlframes daraus. Lokaler Ethernet-Netif-/lwIP-Fehlerpfad, keine Hetzner- oder ENOMEM-Meldung. Der passende Fehlermodus ist belegt; der damalige spontane Einzelfall ohne Detailtrace bleibt rueckwirkend nicht exakt klassifizierbar.

Natuerlicher1MHz-Gegenversuch8x300s:45verpasste Quellframes passend zu45Pi-Fehlframes/Mic-Leerlaeufen/PLC,0UDP-Sequenzluecken amPi,0Mini-Wiedergabefehler/0externeRTP-Verluste. Keine spontane SDK-Fehlerrueckgabe und keine ungeplante Netz-Neuanmeldung; zweiP100-Kontrollrufe ersterVersuch. Neuanmeldepfad false->trueEthernet-Bereitschaft->Socket.begin/neueTransportkennung->Pi-Peerruecksetzung geklaert; physischer/PHY-/SPI-Ausloeser des alten Ereignisses weiterhin offen. Kein neuer Zweistunden- oder akustischer Freigabenachweis.

Original-Mini4MiB/rueckgeleseneBINs sowie112Pi-Dateien/Konfiguration geprueft rueckgesichert; Pilot idle, eigene Gegenstelle/Mitschnitte beendet. Pi107d2b bleibt separat. [Diagnose, Grenzen und Belege](PI107E_W5500_DIAGNOSIS.md).


## Pi107f: SDK-Korrektur und erneuter 4MHz-Nachweis vorbereitet

Separater W5500-Treiber: SEND_OK vor Zeitlimit bewerten, vorher unbestaetigten Versand vor neuem Frame abarbeiten, echte PHY-/SPI-Fehler beibehalten. Erweiterte64Bit-/First-Fault-Diagnose fuer den Ausloeser einer erneuten Neuanmeldung. Zweistunden-/Wiederanlaufkampagne und einmalige kontrollierte Regressionspause vorbereitet; noch kein bestandener Nachweis. [Pruefplan](PI107F_TESTPLAN.md).


## Pi107f: SDK-Zeitlimit korrigiert und Nachweis abgeschlossen

Separates Ziel fahrkorb_s3_w5500_fix109/0.13.5-w5500-fix109: SEND_OK vor rein zeitbedingter Fehlerrueckgabe auswerten, vorher unbestaetigten SEND vor neuem Frame abarbeiten, alte Bestaetigungen bereinigen; echte PHY-/SPI-/ACK-Fehler beibehalten. Kein groesseres Zeitbudget oder neuer Audiopuffer. Neun gemeinsame Policy-Selbsttests pro Boot bestanden. Reale einmalige2Tick-Pause:2025us, ESP_OK, genau ein AUDIO-Paket1333 amPi,0Fehlframes; alter Pi107e-Versuch lieferte bei986us nochESP_FAIL.

4MHz/PCMA64/Pi-LAN/Hetzner:24x300s=7200s/360000Referenzframes plus540s und echtePi-/Mini-Neustarts mit300sNachlauf bestanden. Alle Phasen0SDK-Sendefehler/0Quelltaktluecken/0Pi- und Mini-Software-Wiedergabefehler/0PLC/0RTP-Verluste/zu spaet/Ueberlauf. LokaleUDP- und Vor-Asterisk-RTP-Mitschnitte0Sequenzluecken, alle3Beobachter0Aufzeichnungsverluste. VierP100-Kontrollrufe ersterVersuch. Reserven21/17/22 unveraendert, keine zusaetzliche Zeitachsen-Nachfuehrung.

5317Diagnoseereignisse lueckenlos abgeholt,64Bit-Zeitstempel oberhalb32Bit-Bereich erprobt, unabhaengige First-Fault-Latches leer. Keine ungeplante Neuanmeldung; alter erster PHY-/Versorgungs-/SPI-Ausloeser mangels Wiederholung weiterhin offen. Quelle/Build und vollstaendige Original-Mini-Ruecksicherung geprueft,112Pi-Dateien/Konfiguration geprueft, Pilot idle, eigene Gegenstelle/Mitschnitte beendet. Kein akustischer/AEC-Abnahmenachweis. [Abschlussbericht und Grenzen](PI107F_W5500_FIX_QUALIFICATION.md).


## Pi107g: Wiederholung mit Mini-Buero-WLAN vorbereitet

Nutzer bestaetigt Mini->Buero-WLAN->Pi, Pi->Hetzner weiterLAN; Pi-WLAN/Service-AP aus. Gleicher Ersatz-Mini, PCMA64/Protokoll4/Puffer21-17-22/Quellprioritaet5 und textidentische zentrale Audiofunktionen zuPi107f. W5500 inaktiv, dessen Zeitlimitkorrektur nicht Teil des WLAN-Pfades. WLAN-Ereignis-/First-Fault-/Sendefehlerdiagnose erweitert. Zweistunden- und Wiederanlaufkampagne nach60sStabilitaetspruefung vorbereitet; noch kein bestandener Nachweis. [Pruefplan](PI107G_TESTPLAN.md).


## Pi107g: WLAN-Wiederholung abgeschlossen, verbleibende Sprachverluste

Gleicher Ersatz-Mini ueber Buero-WLAN zum unveraenderten Pi, Pi weiterLAN/Hetzner, PCMA64/Protokoll4/Puffer21-17-22/Quellprioritaet5.24x300s=7200s/360000Referenzframes plus540s und echtePi-/Mini-Neustarts mit300sNachlauf vollstaendig ausgefuehrt; vierP100-Kontrollrufe ersterVersuch. WLAN Kanal1/RSSI-53..-51dBm/Energiesparen aus, keine Trennung oder ungeplante Neuanmeldung.

Hauptlauf5fehlende AUDIO-Datagramme Mini->Pi,5Pi-Fehlframes/PLC,1Mini-Fehlframe/PLC; keine verspaeteten Audioframes,0Mini-Quelltaktluecken/0SDK-Sendefehler/0externeRTP-Verluste. Zusatzruf1weiteresfehlendesAUDIO-Datagramm/Pi-Fehlframe; Nachlauf fehlerfrei. Alle6Uplink-Pakete vom SDK angenommen und im Pi-Kernel nicht vorhanden; alle3Beobachter0Aufzeichnungsverluste. Grenze vorPi-Socket, genaueESP-Treiber/Funk/AP/LAN/Pi-NIC-Trennung offen. Mini-Luecke korreliert exakt mit1ausgelassenemPi-Medientakt; gepruefterRuntime-Code ueberspringt dabei den Audiozeitplatz. Kein nachgewiesener weiterer WLAN-Downlink-Paketverlust; genauerSchedulingausloeser offen.

Vergleich7200s: Pi107c/Pi107f/Pi107g fehlendeUplink-AUDIO-Pakete15/0/5, Pi-Fehlframes28/0/5, Mini-Fehlframes0/0/1. Pi107f bleibt fehlerunauffaelligereReferenz; kein Nullfehler- oder akustischer/AEC-Abnahmenachweis. W5500-Zeitlimitkorrektur nicht im WLAN-Pfad aktiv. GepruefteOriginal-Ruecksicherung,112Pi-Dateien/Konfiguration geprueft, Pilot idle und eigene Beobachter/Gegenstelle beendet. [Abschlussbericht und genaue Zuordnung](PI107G_WLAN_COMPARISON.md).


## Freigabestand Pi107f Ethernet und Firmwarepause

Pi107f Ethernet (0.13.5-w5500-fix109, W5500 mit SPI 4 MHz) ist die einzige freigegebene Mini-Beta. Massgeblich ist der unveraenderte getestete Build 831b5282a90042ccdf6b3b8304cd3b0074b9add1e848490221c73a79df33e4ee. Alle anderen Firmwarestaende sind archivierte Testversionen ohne Freigabe.

Die Firmwareentwicklung pausiert bis ein SPE-Versuchstraeger fuer Zentrale und Fahrkorb zur Verfuegung steht. Keine neue Firmware wurde fuer diese Festschreibung gebaut oder auf Geraete ausgerollt. Synthetische Netzwerkpruefungen sind keine akustische/AEC- oder Serienabnahme.

Siehe [README](../README.md), [Mini-Beta](../output/firmware_beta/README.md), [Testarchiv](../output/archive/firmware_tests/README.md) und [Status](../FIRMWARE_STATUS.json). Historische tmp-Verweise bezeichnen lokale Messdaten und sind keine oeffentlichen Downloads.
