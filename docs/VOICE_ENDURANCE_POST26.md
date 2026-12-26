# Sprach-Dauertests nach der Servertrennung

Copyright © 2026 Jörg Harzmann.

Stand: 18.12.2026. Cloud-Reihe, lokale Vergleiche und gezielte Wiederanlauftests
abgeschlossen, ebenso der unabhängige Pi-AP-Vergleich. Eine
Sprachfreigabe liegt nicht vor. Auch der unten beschriebene Vergleich mit
unabhängigem Internetzugang ist weiterhin auffällig. Weitere Dauertests der
gezielt geänderten Startmarkierungen werden gesondert dokumentiert.

Die erste Cloud-Vergleichsreihe verwendete Backend 0.24.2. Der Pilotserver läuft
nach der weiter unten beschriebenen P100-Korrektur auf 0.24.3.
Der WSS-Sprachweg läuft im separaten
priorisierten Protokollprozess, Telemetrie und Archive im API-Prozess. Die
ESP32-Zentrale verwendete in diesen ersten Reihen den vollständig zurückgelesenen Build 0.11.22
(`9dba86774a06a5172895bd3dab70fa45c5166c2b798985662c807a5fa505146c`).
Die Cloud-Vergleichsreihe verwendete die bisherige Fahrkorb-Firmware 0.11.12.

## Cloud-Priorität auf identischem Firmwarestand

Die spätere Zentrale 0.11.25 ergänzt eine nur im Leerlauf umschaltbare
Socket-Markierung und einen begrenzten Zähler tatsächlich fehlgeschlagener
Heap-Allokationen. Die Fahrkorbsprechstelle blieb unverändert auf 0.11.16.
Vier Rückrufe über den unabhängigen Mobilfunkzugang liefen jeweils mindestens
300 Sekunden mit aktivem 16-MHz-Display, ohne ESP-Service-AP und ohne
PC-WLAN-, HTTP- oder Ping-Verkehr während der Sprachfenster.

| Cloud IP_TOS | Fehlend zum Wiedergabezeitpunkt | verspätet | längstes TLS-Schreiben | Fahrkorb-Leerläufe nach Start |
|---|---:|---:|---:|---:|
| 192, erster Kontrolllauf | 2474 | 29 | 2515 ms | 691 |
| 0 | 33 | 33 | 9 ms | 525 |
| 160 | 17 | 8 | 163 ms | 319 |
| 192, erneuter Kontrolllauf | 2124 | 67 | 2485 ms | 516 |

Die Wiederholung mit 192 reproduziert die großen Störungen auf derselben
Firmware. Damit ist die Markierung ein messbarer Einflussfaktor. Die beiden
anderen Einstellungen beseitigen die Wiedergabelücken noch nicht. Die lokale
UDP-Verbindung zum Fahrkorb blieb in allen vier Fällen auf 192; deren
Prioritätsvergleich wird getrennt durchgeführt.

In beiden 192-Fenstern wurde jeweils eine interne DMA-Allokation über 860 Bytes
abgewiesen. Große TLS-Störungen traten bereits vor dem ersten solchen Ereignis
auf. Eine alleinige Erklärung durch fehlgeschlagene Heap-Allokationen ist damit
nicht belegt. In den Fenstern mit 0 und 160 gab es keine neue solche Abweisung.
Die Fahrkorbsprechstelle meldete keine neuen I²S-, AEC-, Authentifizierungs- oder
Audiosequenzfehler und keine Wiedergabepufferüberläufe in dieser Reihe.

Alle fünf Kontrollrufe wurden serverseitig gespeichert, ohne beobachteten
P100-Zustand FAILED. Der erste benötigte zwei Senderversuche, die übrigen einen.
Eine Sprachfreigabe folgt daraus nicht. Testgegenstellen wurden entfernt.
Beide Geräte erreichten nach zunächst verzögerter WLAN-Anmeldung wieder ihre
Originalkonfiguration, Cloud-/Fahrkorb-Bereitschaft und den ursprünglichen
Service-AP; das eigene PC-Testprofil wurde entfernt. Die Ursache der verzögerten
Anmeldung mit Disconnect-Grund 2 ist noch ungeklärt.

IP_TOS 192 entspricht CS6 und IP-Precedence 6. Espressif ordnet diese Kategorie
AC_VO ohne A-MPDU zu, während Precedence 5 bei IP_TOS 160 AC_VI mit A-MPDU nutzt.
CS6 ist in RFC 4594 für Netzsteuerung vorgesehen. Das erklärt mögliche
Mechanismen, beweist aber weder eine konkrete Funkursache noch eine Behandlung
durch den Internetanbieter. Verifiziert wurden lokale Socket-Optionen; ein
unabhängiger Mitschnitt der WLAN-WMM-Kategorie liegt nicht vor.

Quellen: [Espressif Wi-Fi QoS](https://docs.espressif.com/projects/esp-idf/en/v5.5.5/esp32s3/api-guides/wifi.html#wifi-qos),
[RFC 4594](https://www.rfc-editor.org/rfc/inline-errata/rfc4594.html).

## Lokale UDP-Abgabe und Empfang am Fahrkorb

Zentrale 0.11.26 ergänzt Zähler für angeforderte und vom SDK angenommene
Stationspakete. Diese Zähler beweisen keine Funkzustellung. Zwei weitere
Fünf-Minuten-Fenster hielten die Cloud-Markierung auf 160 und verglichen die
lokale Markierung 192 und 160. Die Zeitfenster der beiden USB-Snapshots sind
unterschiedlich lang; rohe Paketdifferenzen dürfen deshalb nicht direkt als
Verlustzahl interpretiert werden.

| Lokale Zentralen-Markierung | Audio an SDK übergeben | Zentralen-Messzeit | Fahrkorb empfangen | Fahrkorb-Messzeit | Fahrkorb leer | Fahrkorb FIFO verworfen |
|---|---:|---:|---:|---:|---:|---:|
| 192 | 15103 | 302,062 s | 14684 | 300,804 s | 355 | 0 |
| 160 | 15184 | 303,676 s | 15123 | 302,505 s | 20 | 17 |

In beiden Fenstern nahm das SDK sämtliche angeforderten Audioübertragungen an.
Bei einer auf die Fahrkorb-Messzeit normierten Zentralenrate von etwa 50 Frames/s
beträgt der geschätzte Empfangsfehlbetrag rund 356 beziehungsweise 2 Frames.
Beim zweiten Fenster erklären die zusätzlich 17 FIFO-Verwerfungen einen großen
Teil der verbleibenden Leerläufe. Damit sind fehlende Zustellung vor dem
Wiedergabepuffer und Verwerfungen im Wiedergabepuffer getrennt sichtbar.
Die Zähler allein trennen einen Funk-/AP-Verlust noch nicht von einem Verlust
im empfangsseitigen Netzwerkstack vor der protokollgeprüften Audioannahme.

Die zentrale WLAN-Signalstärke lag im Mittel bei −50,7 beziehungsweise −53,2 dBm;
auch diese Reihe war keine Messung unter konstanten Laborfunkbedingungen.
Cloud-seitig wurden 16/16 beziehungsweise 37/34 fehlende/verspätete Frames
gezählt. Eine alleinige lokale Prioritätsänderung beseitigt die Cloud-Lücken
somit ebenfalls nicht.

Das dritte Fenster mit lokaler Markierung 0 wurde nach einem Verbindungsabbruch
beendet. Zuletzt fiel das Signal auf −83 dBm an der Zentrale und −74 dBm am
Fahrkorb. Im selben Abschnitt wurden 57 interne DMA-Allokationen über 860 Bytes
abgewiesen und 57 Audioübertragungen vom SDK nicht angenommen. Dieser schwache
Funkabschnitt erlaubt keinen sauberen Schluss über die Markierung 0. Der letzte
geplante 192-Kontrolllauf wurde nicht durchgeführt. Die Reihe ist daher
**teilweise durchgeführt**, keine abgeschlossene Vierfach-Gegenprobe.

Alle drei davor ausgeführten Typ-3-Kontrollrufe wurden mit jeweils einem
Senderversuch gespeichert, ohne beobachteten FAILED-Zustand. Testgegenstellen
und Mitschnitte wurden beendet. Die vollständige Originalkonfiguration,
Betriebs-WLAN-Anmeldung, Cloud-/Fahrkorb-/AEC-Bereitschaft und der Service-AP
wurden anschließend tatsächlich wiederhergestellt und geprüft.

Als gezielter Folgestand wird 0.11.27 mit Cloud- und Zentralen-UDP-Startwert 160
geprüft. Die bisherigen SIP-Profile behalten ihre bisherigen Socket-Startwerte;
die Fahrkorb-Firmware 0.11.16, Audioverfahren, Taktung und Puffer bleiben gleich.
Die neue Reihe verwendet wieder das Betriebs-WLAN mit sechs mindestens
fünfminütigen Fenstern, wechselndem Service-AP und Wiederanlauftests.

## Linux-Vergleichsimage

Ein vollständiges Pi-B-LAN-Testimage ist erstellt. Es enthält den bisherigen
Headless-Simulator mit Weboberfläche sowie eine getrennte Linux-Referenz des
Cloud-Sprachtransports. Es enthält keine Pilot-Zugangsdaten. Die Referenz
übernimmt noch keine Fahrkorb-UDP-/GPIO-/AEC-Aufgaben einer vollständigen
Notrufzentrale. Beide ARMv6-Bibliotheken und das rekonstruierte Anwendungspaket
aus dem fertigen Image wurden geprüft; der ARMv6-Jitter-/C-ABI-Test ist bestanden.
In einem QEMU-Snapshot startete die Simulator-Webanwendung. Dafür wurde nur eine
externe Emulationskopie des Gerätebaums am nicht unterstützten Energieregler
angepasst; Kernel und Gerätebaum im ausgelieferten Image sind unverändert.
Der reale Pi-B-Start und der LAN-Cloudvergleich stehen noch aus.
Siehe [Start und Prüfgrenzen](PIB_LAN_TESTIMAGE.md).

## Cloud-Vergleich

Sechs private Vollduplex-Rückrufe über den tatsächlichen Hetzner-WSS-Weg,
jeweils mindestens 300 Sekunden; zusammen rund 30,8 Minuten ausgewerteter
Sprachbetrieb. Gegenstelle war ausschließlich `bench26`, ohne Audioaufnahme
oder Wiedergabe am PC. Zwischen den Gesprächen wurde die Zentrale neu gestartet.
Der Service-AP wechselte zwischen aktiv und deaktiviert; WLAN-Stationsbetrieb
und WLAN-Energiesparmodus 0 der Zentrale blieben bestehen.

| Lauf | Service-AP | Fehlende RTP-Frames | RTP late | Fahrkorb play_drops zusätzlich |
|---|---|---:|---:|---:|
| 1 | aktiv | 0 | 0 | 1 |
| 2 | aus | 0 | 0 | 0 |
| 3 | aktiv | 0 | 0 | 0 |
| 4 | aus | 178 | 0 | 0 |
| 5 | aktiv | 62 | 0 | 0 |
| 6 | aus | 5 | 5 | 0 |
| Gesamt | | 245 | 5 | 1 |

`rtp_lost` zählt Frames, die zum Wiedergabezeitpunkt fehlen, in Richtung
Hetzner → ESP32-Zentrale. `rtp_late` ist kein zusätzlicher unabhängiger Verlust;
derselbe Frame kann beide Zähler betreffen. Simulator-Telemetriedatensätze werden
mit diesen Zählern nicht gemessen. Zusätzlich entstanden 37 RTP-Pufferüberläufe,
42 RTP-Neusynchronisierungen und 189 Queue-Verwerfungen des Cloud-Sprachtransports.
Der letzte Queue-Zähler unterscheidet bisher nicht zwischen Empfang und Senden.

Beide P100-Kontrollrufe vor und nach der Reihe wurden mit je einem Sendeversuch
quittiert und beendet. Das ersetzt keine Prüfung des physischen Notruftasters.
Alle Gespräche wurden beendet, die öffentliche Gerätekonfiguration wurde exakt
wiederhergestellt und der temporäre Testanschluss entfernt. Die Mitschnittprozesse
wurden beendet und ihre Belege gesichert.
Die Fahrkorb-Zähler für I²S-Empfangsfehler, I²S-Sendefehler, Mikrofon-Verwerfungen
und Authentifizierungsfehler stiegen während der Reihe nicht an.

## Eingrenzung der verbleibenden Störungen

Der Mitschnitt zwischen Protokollprozess und Proxy hatte **null Capture-Verluste**.
In keinem der sechs Gesprächsfenster gab es dort eine Ausgabeunterbrechung über
80 ms. Der größte Abstand zwischen TCP-Datensegmenten betrug rund 63,3 ms.
Die zuvor belegte 235-ms-Ausgabepause des gemeinsamen API-Prozesses wurde in
dieser Reihe nicht erneut beobachtet.

Die großen neuen Störungen entstehen hinter dieser Grenze. Im fünften Lauf
wurden auf dem Internet-TCP-Weg Wiederholungen bereits gesendeter Sequenzen in
beiden Richtungen erfasst. Eine Unterbrechung des ankommenden TCP-Datenstroms
betrug rund 1,14 s; der ESP32 erfasste gleichzeitig rund 1,15 s im TLS-Schreiben
und 1,16 s zwischen RTP-Empfängen. Im vierten Lauf erreichte ein TLS-Schreibvorgang
rund 1,87 s. Die Zentralen-Hauptschleife lief dabei weiter; ihr gemessener Abstand
blieb unter 34 ms.

Senden und Empfangen verwenden im ESP32 denselben TLS-Task. Ein wartender
Schreibvorgang bedient deshalb währenddessen auch den Empfang nicht. Das ist
eine zusätzliche Kopplung; ein größerer Audiopuffer beseitigt die zugrunde
liegende Transportunterbrechung nicht. Der Mitschnitt am Internetinterface hatte
694 Capture-Verluste. Aus dort fehlenden Aufzeichnungen allein wird deshalb kein
Netzwerkverlust abgeleitet; die tatsächlich erfassten TCP-Wiederholungen und die
unabhängigen Gerätezeitmessungen tragen den Befund.

Eine eindeutige Trennung zwischen WLAN/AP, lokalem Netz und WAN/DSL ist damit
noch nicht gelungen. Störungen traten mit und ohne Service-AP auf. Die bisherigen
Daten belegen deshalb keinen Nutzen einer Auslagerung allein des Service-AP.

Der einzelne Fahrkorb-Überlauf trat dagegen bei null RTP-Unterläufen der Zentrale
auf. Während der großen Cloud-Störungen stieg dieser Fahrkorb-Zähler nicht an.
Er ist daher getrennt zu untersuchen. Die Fahrkorb-Diagnose 0.11.13 erfasst dazu
Ankunftsabstände, Hauptschleifen- und Codec-Zeiten, leere Wiedergabequeues und
verworfene Sequenzen. Puffergrößen, Audiotakt, Prioritäten und P100-Formate werden
für diese Messung nicht verändert. Vor Übernahme wurde der gesamte bisherige
8-MiB-Flashstand privat gesichert. Alle drei neuen BIN-Dateien wurden vollständig
zurückgelesen und bytegenau bestätigt. Der Diagnosebuild lautet
`af6a02b60332bf0a82c4d3b686510f5f6c2538f31eb768bf7d0ddd90ce663ea7`.

## Lokale Vergleiche und Wiederanlauf

Vier reguläre Gesprächsfenster von jeweils mindestens fünf Minuten prüften den
lokalen UDP-Sprachweg zwischen PC, Zentrale und Fahrkorb ohne Internet.

| Versuch | Zentrale lost / late | PC lost / late | Fahrkorb zusätzliche Überläufe |
|---|---:|---:|---:|
| PC am ESP-Service-AP, Webabfragen über LAN/AP | 12 / 9 | 51 / 46 | 21 |
| ESP-Service-AP ohne Client, Webabfragen über LAN | 4 / 4 | 2 / 2 | 1 |
| ESP-Service-AP aus, Webabfragen über LAN | 17 / 0 | 0 / 0 | 0 |
| ESP-Service-AP aus, keine Webabfragen oder Pings | 21 / 15 | 0 / 0 | 0 |

Die geplante einstündige erste Reihe wurde nach dem vollständig gemessenen ersten
Fünf-Minuten-Fenster kontrolliert beendet, um die reproduzierte Störung
einzugrenzen. Sie gilt ausdrücklich nicht als bestandener einstündiger Test.

Im ersten Fenster erreichte der Ankunftsabstand am Fahrkorb 430,7 ms. Der größte
Codec-Abstand blieb bei 20,7 ms, der größte Abstand der Fahrkorb-Hauptschleife bei
43,1 ms. Die Zentrale erfasste höchstens 8,7 ms zwischen den Abfragen ihres
UDP-Empfangstasks und keine Verwerfung dieser Empfangsqueue. Die PC-Testquelle
erfasste keinen Sendeabstand über 80 ms. Gleichzeitig waren Zentrale und Fahrkorb
zeitweise per Ping verzögert oder nicht erreichbar, während der kabelgebundene
Gateway zeitnah antwortete. Das grenzt die großen lokalen Pausen auf den
Funkpfad einschließlich Treiber/AP ein; es ersetzt keinen unabhängigen Funkmitschnitt.

Auch im ruhigen Betrieb blieben einzelne kurze Fahrkorb-Unterläufe bestehen.
Diese können mit den bisherigen Zeitmessungen noch nicht vollständig zwischen
Ankunftsjitter und Verarbeitung aufgeteilt werden. Ein größerer Audiopuffer wurde
nicht auf Verdacht eingebaut. Ein zusätzlicher ESP32 allein für den Service-AP
ist durch diese Ergebnisse noch nicht als Abhilfe begründet.

Die separat wiederholte Wiederanlaufprüfung bestand: eine Sekunde RTP-Ausfall
ließ das Gespräch bestehen; acht Sekunden führten zum vorgesehenen Abbruch mit
anschließend erfolgreichem Neuanruf. Drei Zentralen-Warmstarts und ein
Fahrkorb-Warmstart mit erneutem Vollduplex-Gespräch bestanden ebenfalls.
Konfiguration, Betriebs-WLAN und Service-AP wurden anschließend wiederhergestellt.
Diese gezielt erzeugten Unterbrechungen zählen nicht zu den regulären Messfenstern.

## Weiterer Nachweis

Der Pi-Service-AP wurde als unabhängiger WLAN-Zugang mit demselben Hetzner-Pilotweg
verglichen. Der erste Anlauf wurde vor dem Sprachfenster abgebrochen, weil ein
P100-Kontrollruf zwei Versuche benötigte. Dabei wurde ein zusätzlicher
Übertragungsaufruf während der asynchronen Telegrammspeicherung reproduziert.
Ein Regressionstest bestätigt die Ursache; die Serversperre gegen diesen
zusätzlichen Aufruf wurde mit Backend 0.24.3 auf dem Pilotserver installiert.
Die Gesamtprüfung bestand mit 324 Tests und zehn übersprungenen Tests. Der
Deploy prüfte 132 laufende Anwendungsdateien und neun ausgelieferte Webdateien
gegen das tatsächliche Transferarchiv. Datenbankschema, Firmware und Audiopuffer
blieben unverändert. Eine positive Quittierung erfolgt weiterhin erst nach
erfolgreicher Speicherung.

Die erneute Reihe über den Pi-AP lief mit unveränderter Zentrale 0.11.22 und
Fahrkorb 0.11.13, deaktiviertem ESP-Service-AP, ohne PC-WLAN-Client und ohne
Webabfragen während der Sprachfenster. Beide P100-Kontrollrufe vor/nach der Reihe
bestanden mit je einem Versuch.

| Pi-Fenster, jeweils mindestens fünf Minuten | Zentrale lost / late | Fahrkorb Überläufe | Fahrkorb Unterläufe im gemessenen Sprachfenster |
|---|---:|---:|---:|
| 1 | 0 / 0 | 0 | 0 |
| 2 | 0 / 0 | 0 | 1 |
| 3 | 336 / 17 | 0 | 2 |

Im dritten Fenster entstanden zusätzlich 43 RTP-Überläufe, 48
Neusynchronisierungen und 240 Cloud-Transportverwerfungen. Der Pi-AP beseitigt die
großen Transportstörungen somit nicht. Beide WLAN-Zugänge teilen weiterhin
denselben Internetzugang; der spätere unabhängige WAN-Vergleich ist unten dokumentiert.

Bei einer großen Episode blieb die Ausgabe vom Protokollprozess zum Proxy unter
30 ms Abstand. Am äußeren TCP-Weg wurden dagegen Abstände bis rund 608 ms
abgehend zum Gerät und 997 ms in der Gegenrichtung erfasst. Gleichzeitig wartete
das TLS-Schreiben der Zentrale rund 1,06 s, der RTP-Empfang pausierte rund 1,07 s.
Eine kleinere Episode zeigte 129 ms RTP-Ankunftsabstand und eine rund 104 ms lange
Pause im Fortschritt der TCP-Quittierung vom Gerät. Die Mitschnittqualität wird
jeweils separat ausgewertet; die Daten beweisen keine alleinige DSL-Ursache.

Der einzelne Fahrkorb-Unterlauf im zweiten Fenster lag bei weiterlaufendem
Codec (19,99 ms Abstand), einer folgenden Audioankunft nach 67,98 ms und einer
Hauptschleifenpause von 42,78 ms. Authentifizierung, Sequenzprüfung und I²S
meldeten keinen Fehler. Die zusätzliche Diagnose 0.11.14 trennt deshalb die
Zeitspannen von AEC, USB, Anzeigezustandsübergabe, Empfang und Senden; darin ist
auch eine mögliche Verdrängung durch höher priorisierte Tasks enthalten.
Eine Prioritäts- oder Pufferänderung erfolgt nicht allein aufgrund dieses
zeitlichen Zusammentreffens.

## Fahrkorb-Verarbeitung und kabelgebundener WAN-Vergleich

Mit vollständig zurückgelesener Diagnose 0.11.14 folgte ein weiteres lokales
Fünf-Minuten-Fenster ohne Internet, ESP-Service-AP, Webabfragen oder Pings.
PC und Zentrale erfassten keine RTP-Verluste; der Fahrkorb erfasste drei
Unterläufe und keinen Überlauf. Der größte Ankunftsabstand betrug 103,5 ms,
der Hauptschleifenabstand 41,6 ms. Die längsten gemessenen Arbeitsspannen
betrugen AEC 25,0 ms, USB 17,1 ms, Anzeigezustandsübergabe 21,1 ms, Empfang
22,4 ms und Senden 37,1 ms. Diese Spannen enthalten Verdrängung durch andere
Tasks und sind keine reinen CPU-Rechenzeiten.

Die anschließenden Ausfall-/Wiederanlaufprüfungen bestanden erneut: kurzer
Ausfall ohne Gesprächsabbruch, langer Ausfall mit anschließendem Neuanruf,
drei Zentralen-Warmstarts und ein Fahrkorb-Warmstart mit erneutem
Vollduplex-Gespräch. Die ursprüngliche öffentliche Konfiguration wurde vor dem
nächsten Versuch bestätigt.

Ein zusätzlicher 180-s-Echotest band den PC ausdrücklich an seine kabelgebundene
Adresse. Über die bestehende, gepinnte SSH-Verbindung zum Pilotserver wurden
8.973 Frames von je 200 Byte zurückgegeben, ausschließlich Sequenzen, Zeitstempel
und Nullen. Nach zwei Sekunden Anlaufzeit blieben 8.900 ausgewertete Frames:
maximaler PC-Sendeabstand 27,2 ms, Empfangsabstand am Server 40,6 ms und am PC
63,6 ms; keine Empfangslücke über 80 ms. Die maximale Rundlaufzeit betrug im
ausgewerteten Fenster 138,6 ms. Die anfangs fast einsekündige Rundlaufzeit der
ersten, während des SSH-Aufbaus gepufferten Frames wird gesondert erhalten.

Dieser kurze Test lief zu einer anderen Zeit und über TCP/SSH mit anderer
Transport-/QoS-Konfiguration als WSS. Er beweist weder einen fehlerfreien Internetzugang noch
eine alleinige ESP32-Ursache. Der anschließende unabhängige WAN-Vergleich ist
unten dokumentiert.

Der gezielte Versuch 0.11.15 verglich auf demselben Image die Prioritäten
4 / 1 / 4 der Fahrkorb-Medien-/Steuerschleife in drei Fünf-Minuten-Fenstern.
Codec-TX bleibt auf 5, AEC auf 4; Puffer, Takt und Protokolle bleiben gleich.
Prioritätsänderungen sind nur im Ruhezustand zulässig.

| Fenster | Priorität | Schleifenabstand maximal | Audioankunft maximal | Fahrkorb Unterläufe im Sprachfenster |
|---|---:|---:|---:|---:|
| 1 | 4 | 23,2 ms | 79,0 ms | 2 |
| 2 | 1 | 44,0 ms | 80,1 ms | 2 |
| 3 | 4 | 24,6 ms | 95,0 ms | 3 |

PC und Zentrale erfassten in allen drei Fenstern null RTP-Verluste und
Verspätungen. Der Fahrkorb erfasste keinen Überlauf und keine AEC-, I²S- oder
Mikrofonfehler. Ungültige Prioritäten und Änderungen während eines Gesprächs
wurden auf dem Gerät zurückgewiesen. Die anschließenden Ausfall-/Wiederanlauftests
bestanden erneut, die ursprüngliche Konfiguration wurde wiederhergestellt.
Der Vergleich verbessert die Verarbeitungsreserve, beseitigt aber die verbleibenden
Ankunftsschwankungen nicht.

Der Versuch 0.11.16 prüfte deshalb eine Anlaufreserve von vier Frames
innerhalb der unveränderten fünf Queueplätze, ausschließlich bei Vollduplex.
Typisch entstehen dadurch 60 ms zusätzliche Anlaufzeit. Nach 60 ms beobachteter
Wartezeit wird beim nächsten Codec-Aufruf auch mit weniger Frames begonnen;
der bestätigte Codec-Takt begrenzt diese Zusatzwartezeit auf ungefähr 80 ms.
Halbduplex/PTT und P100 werden auf dem bisherigen Pfad verarbeitet. Beabsichtigte
Anlaufstille wird getrennt gezählt; spätere Unterläufe behalten ihre bisherige
Bedeutung. Native Tests für Medienwechsel, leere Folgepakete, Rückkehr zum
unverzögerten Pfad und Zeitüberlauf bestanden.

Der Hardwarevergleich auf demselben Image lief mit unveränderter Priorität 4
in drei Fünf-Minuten-Fenstern, Anlaufreserve 4 / 0 / 4 Frames. Der Fahrkorb
erfasste 1 / 4 / 1 spätere Unterläufe und keinen Überlauf. Die tatsächliche
Anlaufreserve betrug in beiden eingeschalteten Fenstern rund 60 ms. Es gab
jeweils genau einen Anlauf, keinen Medienwechsel und keine zurückgesetzten
Zähler innerhalb des Fensters. Eine erneute Anlaufreserve verdeckt somit keine
späteren Lücken. Die maximale Schleifenpause blieb zwischen 24,0 und 25,3 ms;
AEC, I²S, Mikrofon und Authentifizierung meldeten keinen Fehler. Die Zentrale
erfasste in allen drei Fenstern null RTP-Verluste und Verspätungen; der PC
erfasste nur im mittleren Fenster einen Verlust und eine Verspätung.

Ungültige Parameter, teilweise anzuwendende ungültige Kombinationen und
Änderungen während eines Gesprächs wurden zurückgewiesen. Kurzer und langer
Medienausfall, drei Zentralen-Warmstarts und ein Fahrkorb-Warmstart mit erneutem
Vollduplex-Gespräch bestanden anschließend wieder. Konfiguration und
Standardwerte wurden bestätigt. Die Änderung verringert die beobachteten
Unterläufe, beseitigt sie jedoch nicht; keines der beiden Vergleichsfenster
mit Anlaufreserve war vollständig lückenfrei. Die zusätzliche Anlaufzeit ist
vor einer Sprachfreigabe auch akustisch zu beurteilen.

Der akustische Vergleich bleibt auf Wunsch des Anwenders zurückgestellt.
Netzwerkzähler und Teststille belegen keine vollständige hörbare Sprachqualität.

## Unabhängiger Internetzugang

Zentrale 0.11.22 und Fahrkorb 0.11.16 verwendeten für sechs weitere private
Hetzner-Rückrufe denselben unabhängigen Hotspot. Die eigene Service-AP-Funktion
der Zentrale war abgeschaltet. Der abweichende öffentliche Internet-Ausgang
wurde mit einer an das PC-WLAN gebundenen HTTPS-Markierung und dem tatsächlich
verbundenen Sprach-Client am Server unabhängig bestätigt. Der ursprüngliche
DSL-/elmeg-Zugang war damit nicht Teil dieses Geräte-Sprachwegs.

| Fenster | Sekunden | Fehlende Wiedergabeframes Zentrale | RTP late | Fahrkorb Überläufe | Fahrkorb spätere Unterläufe |
|---|---:|---:|---:|---:|---:|
| 1 | 303,4 | 876 | 18 | 10 | 415 |
| 2 | 305,0 | 766 | 19 | 21 | 436 |
| 3 | 311,0 | 1066 | 9 | 11 | 408 |
| 4 | 309,9 | 1004 | 11 | 2 | 399 |
| 5 | 302,5 | 1368 | 22 | 1 | 420 |
| 6 | 306,1 | 1093 | 7 | 1 | 405 |
| Gesamt | 1837,9 | 6173 | 86 | 46 | 2483 |

Die Fahrkorb-Differenzen beziehen sich auf die gemessenen Sprachfenster,
ohne Gesprächsaufbau und -abbau. Die fehlenden und verspäteten Frames der
Zentrale sind weiterhin überlappende Wiedergabezähler, keine Zählung endgültig
verlorener UDP-Datagramme. Zusätzlich erfasste die Zentrale in diesen Fenstern
940 RTP-Überläufe, 1056 Neusynchronisierungen und 4399 Verwerfungen der gemeinsamen
Cloud-Sprachqueues. Die Geräte liefen ohne Neustart innerhalb der Fenster;
Fahrkorb-Medienkennung und AEC blieben stabil, die erfassten I²S-, Mikrofon-,
Authentifizierungs- und Audiosequenzfehler stiegen nicht an.

Die ersten beiden Fenster liefen ohne PC-WLAN-Verbindung. Ab dem dritten
Fenster wurde für rund 15 Minuten ein zusätzlicher PC-Client mit ausdrücklich
annotierten, an dieses WLAN gebundenen Beobachtungen zugeschaltet: HTTPS-HEAD
etwa zweimal pro Sekunde und lokale Pings auf Gateway, Zentrale und Fahrkorb
etwa einmal pro Sekunde. Anschließend wurde dieser Client wieder getrennt;
auch im letzten Sprachfenster traten danach weitere Lücken auf. Diese geänderten
Bedingungen werden nicht als sechs identische unbeeinflusste Referenzfenster gewertet.

Alle 1795 HTTPS-Abfragen waren erfolgreich; der größte gemessene Abstand bis
zur Antwort auf einer bestehenden Verbindung betrug 502,6 ms. Von je 1159
lokalen Pings scheiterten 13 zur Zentrale, 18 zum Fahrkorb und 10 zum Gateway.
Der unabhängige Zugang war somit ebenfalls nicht vollkommen störungsfrei.
In einer gezielt korrelierten Zehn-Sekunden-Episode mit 89 zusätzlichen fehlenden
Sprachframes waren dagegen 21 HTTPS-Abfragen erfolgreich (maximal 164,5 ms)
und je 13 lokale Pings ohne Ausfall. Das spricht gegen einen vollständigen
gleichzeitigen Netzausfall, schließt Störungen einzelner Flüsse aber nicht aus.

Der Mitschnitt zwischen Protokollprozess und Proxy erfasste 207186 Header ohne
Capture-Verlust. Die größte abgehende Datensegmentpause in den sechs Fenstern
betrug 37,6 ms; keine überschritt 80 ms. Am äußeren TCP-Weg wurden tatsächlich
wiederholte Payload-Sequenzen in beiden Richtungen erfasst. In der korrelierten
Episode blieb die kumulative Server-Empfangsbestätigung rund 1196 ms unverändert,
obwohl bereits spätere Bytes ankamen. Das belegt eine fehlende oder verspätete
Strecke im geordneten TCP-Bytestrom vor der Serveranwendung. Es lokalisiert
diesen Vorgang noch nicht zwischen ESP32, Funkweg und weiterem Netz.

Gleichzeitig erreichte das TLS-Schreiben der Zentrale bis zu 2549 ms. Da derselbe
Task den Empfang bedient, pausiert dabei auch die Verarbeitung ankommender
Cloud-Sprachframes. Die Zentralen-Hauptschleife blieb in den Fenstern bei maximal
rund 20 ms, der Fahrkorb-Codec bei maximal rund 20,7 ms. Zeitweise meldete das
Gerät außen einen vollen TCP-Empfangspuffer; der Server meldete dort keinen.
Das ist mit der Kopplung vereinbar, beweist allein aber nicht deren ursprünglichen
Auslöser. Der äußere Mitschnitt hatte 854 Capture-Verluste; fehlende Aufzeichnungen
werden deshalb nicht als verlorene Netzwerkpakete ausgegeben. Die positiven
Wiederholungs- und ACK-Befunde sowie die separaten Gerätemessungen bleiben erhalten.

Die äußeren aufgezeichneten IP-Pakete trugen in beiden Richtungen TOS 0,
ebenso in den zuvor gesicherten Betriebs-WAN-/Pi-AP-Mitschnitten. Eine lokal
bestätigte Socket-Priorisierung belegt deshalb keine durchgängige WAN-Priorität
und auch keine überprüfte WMM-Klasse auf dem Funkweg.

Beide P100-Kontrollrufe wurden beendet und jeweils einmal serverseitig gespeichert.
Der erste benötigte jedoch **zwei Sendeversuche am Gerät**, der abschließende einen.
Eine einzelne gespeicherte Serverzeile darf nicht mit einem einzigen Sendeversuch
gleichgesetzt werden. Der behobene Persistenz-/D-Ton-Wettlauf ersetzt keinen Nachweis
eines störungsfreien Transports.

Die ursprünglichen öffentlichen Gerätekonfigurationen, das Betriebs-WLAN, Cloud-
und Fahrkorb-Bereitschaft sowie der Service-AP wurden anschließend bestätigt.
Das eigene temporäre PC-WLAN-Profil, die private Testgegenstelle und die drei
Mitschnittcontainer wurden entfernt; Headerdaten und Prüfsummen sind privat gesichert.
Der ursprüngliche DSL-/elmeg-Zugang und allein der ESP32-Service-AP erklären die
Störung somit nicht. Eine Auslagerung nur des Service-AP ist weiterhin keine
belegte Abhilfe. Eine vollständige Sprachfreigabe bleibt ausstehend.

## Anzeigetakt und Messzugriffe

Der anschließende Vergleich verwendete weiterhin dieselbe Zentrale 0.11.22,
denselben Fahrkorb 0.11.16 und den unabhängigen Hotspot. Der Pixeltakt wurde
ausschließlich im Ruhezustand über die vorhandene Diagnose auf 8 / 16 / 8 MHz
gesetzt. Zeichnen und Eingabe blieben aktiv; Puffer, Protokolle und Audiotakt
wurden nicht geändert. Ein weiteres Fenster verwendete wieder 16 MHz, während
innerhalb des Sprachfensters weder Zentrale noch Fahrkorb per USB abgefragt wurden.
PC-WLAN, HTTP-Abfragen und Pings blieben in diesen vier Fenstern aus.

| Fenster | Pixeltakt | USB im Sprachfenster | Sekunden | Fehlende Wiedergabeframes | RTP late | Fahrkorb Überläufe | Fahrkorb spätere Unterläufe |
|---|---:|---|---:|---:|---:|---:|---:|
| 1 | 8 MHz | beide Geräte, etwa alle 10 s | 303,5 | 2161 | 34 | 15 | 840 |
| 2 | 16 MHz | beide Geräte, etwa alle 10 s | 305,5 | 2555 | 29 | 24 | 722 |
| 3 | 8 MHz | beide Geräte, etwa alle 10 s | 307,8 | 2539 | 36 | 14 | 1089 |
| 4 | 16 MHz | nur vor und nach dem Fenster | 309,8 | 2415 | 51 | 8 | 715 |

Ein halbierter Pixeltakt und das Weglassen laufender USB-Abfragen reichen
jeweils nicht als Abhilfe. Die ursprünglichen Konfigurationen, das Betriebs-WLAN,
16 MHz, aktive Eingabe und Service-AP sowie Cloud-/Fahrkorb-Bereitschaft wurden
nach beiden Reihen bestätigt; die jeweiligen privaten Testgegenstellen und
Mitschnittcontainer wurden entfernt.

Im Anzeigevergleich hatte der innere Mitschnitt keine Verluste und maximal
34,1 ms Abstand zum Gerät; auch der äußere Mitschnitt hatte diesmal **null
Capture-Verluste**, zeigte aber Pausen bis rund 2,46 s. Im Fenster ohne USB
blieb der innere Abstand unter 42,2 ms bei null Capture-Verlusten, während
das Gerät rund 2,49 s TLS-Schreibdauer und 2,53 s RTP-Ankunftsabstand erfasste.
Der äußere Mitschnitt dieses Fensters hatte 99 Capture-Verluste.

Die CPU-Laufzeitsnapshots vor und nach dem ersten Anzeigefenster enthielten
im Mittel rund 48,7 % Leerlauf auf Kern 0 und 56,2 % auf Kern 1. Das schließt
kurze Verdrängungen nicht aus. Der SDK-Tiefstwert der internen Heaps betrug
852 Byte und später 440 Byte. Dieser über die Laufzeit gebildete Wert ist
keine Zeitreihe und kein Beleg eines konkret fehlgeschlagenen Speicherzugriffs.
Die geprüfte SDK-Konfiguration bevorzugt bei normalem `malloc` oberhalb von
4096 Byte bereits PSRAM. Aus den zusammen 14 KiB großen USB-JSON-Dokumenten
darf deshalb kein entsprechender interner Speicherverbrauch oder Gewinn
abgeleitet werden. Treiberpuffer und interne Reserven wurden nicht blind geändert.

Im Fenster ohne USB blieb der private serverseitige RTP-Testpeer nahezu
gleichmäßig getaktet, obwohl die tatsächlichen Endgerätezähler große Lücken
belegten. Dieser Abschnitt des serverseitigen Medienwegs ist somit kein
Nachweis einer regelmäßigen Ankunft am ESP32. Maßgeblich bleiben die
Gerätezeitmessungen und die tatsächlichen WSS-/TCP-Grenzen.

Die P100-Prüfungen im Anzeigevergleich benötigten vor der Reihe einen und
danach zwei Sendeversuche. Vor dem Fenster ohne USB erreichte der Sender
zunächst `FAILED` mit Zählerstand 4 und begann anschließend einen neuen
Wählablauf; nach dem Fenster waren zwei Sendeversuche erforderlich. Jeweils
eine abschließend gespeicherte Serverzeile belegt daher keine erfolgreiche
erste Übertragung. Die Ausführung dieser Testreihen ist abgeschlossen,
ihre Sprach-/P100-Qualitätsbewertung bleibt negativ.


## Ergebnis des aktuellen Ausgangsstands 0.11.27 / Fahrkorb 0.11.16

Sechs Sprachfenster mit zusammen 1838,46 Sekunden wurden abgeschlossen. Die
sieben Typ-3-Kontrollrufe wurden jeweils mit einem Senderversuch verarbeitet,
ohne beobachteten FAILED-Zustand. Gez�hlt wurden insgesamt 81 fehlende und
64 versp�tete Cloud-Frames sowie 292 Fahrkorb-Leerl�ufe und 261
Fahrkorb-FIFO-Verwerfungen. Der Stand ist nicht l�ckenfrei.

Die lokale Wiederanlaufpr�fung bestand die Wiederwahl nach einer kurzen und
einer achtsek�ndigen RTP-Unterbrechung sowie nach drei Zentralenneustarts.
Die anschlie�ende Wiederwahl nach einem Fahrkorb-Neustart erreichte dagegen
nicht den erwarteten Testzustand. Die Originalkonfiguration und die aktuelle
Cloud-/Fahrkorb-/AEC-Bereitschaft wurden danach tats�chlich gepr�ft und
wiederhergestellt. Dieses Ergebnis ist noch zu untersuchen; keine Sprachfreigabe.

Fahrkorb 0.11.17 mit neun intern gespeicherten Wiedergabeframes wurde gebaut,
aber wegen dieser fehlgeschlagenen Wiederanlaufpr�fung **nicht �bertragen**.
Die automatische Fortsetzung wurde gestoppt. Im Ger�t bleiben Zentrale
0.11.27 und Fahrkorb 0.11.16. Der geplante Vergleich mit dem gr��eren Puffer
steht noch aus und darf nicht als bestanden dargestellt werden.

Das vollst�ndige Pi-B-LAN-Image 42 ist separat fertiggestellt und gepr�ft.
Es enth�lt den korrigierten ELENA-Anwendungsheartbeat. Ein 31-Sekunden-TLS-Test
mit echter ARMv6-Bibliothek und drei Anwendungsheartbeats bestand ohne
Internet-/Pilotzugriff oder Audiowiedergabe. Auch der QEMU-Start der
Simulator-Webanwendung bestand; der reale Pi-/LAN-Test ben�tigt noch den
Hardwarestart durch den Benutzer. Der bekannte Pi unter 192.168.1.99 liefert
weiterhin den bisherigen Simulator-Build.


Nachtrag 18.12.2026: Die Wiederanlaufursache der lokalen PC-Gegenstelle
wurde eingegrenzt und korrigiert. Aktueller Nachweis: VOICE_RESTART45.md.


Nachtrag 18.12.2026: Bereinigter Halb-/Vollduplex-Vergleich abgeschlossen.
Ergebnisse und Grenzen: VOICE_DUPLEX50.md. Vorreihe 48 war beeintraechtigt.
