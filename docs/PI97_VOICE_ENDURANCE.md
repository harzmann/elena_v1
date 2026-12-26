# Pi97: gleicher Sprachstand über WLAN und LAN

Copyright (c) 2026 Joerg Harzmann.

Abgeschlossene digitale Versuche mit Pi3-Central-0.1.8 und Fahrkorb 0.11.27. Je **7200 s Referenz-Sprachverkehr in 24 × 300-s-Gesprächsfenstern**, anschließend je ein 540-s-Einzelruf, tatsächliche Pi- und Fahrkorb-Neustarts, P100-Kontrollrufe und 300-s-Nachtest. Kein einzelnes ununterbrochenes Zweistundengespräch. Kein Headset: akustische Qualität und Gesamtlatenz bleiben ungeprüft.

| Zähler im Zweistundenlauf | Pi94: Internet WLAN | Pi97: Internet LAN |
|---|---:|---:|
| RTP für Wiedergabe vermisst | 0 | 0 |
| RTP verspätet verworfen | 0 | 0 |
| Mikrofon-Pufferlücken am Pi | 20 | 0 |
| Mikrofon-Pufferüberläufe am Pi | 4 | 0 |
| Fahrkorb-Wiedergabeunterläufe | 6 | 0 |
| Fahrkorb-Wiedergabeverwerfungen | 0 | 0 |
| Audio endgültig lokal abgewiesen | 2 | 0 |
| Fehlgeschlagene Treiber-Sendeversuche | 58 | 0 |
| Nach lokaler Ablehnung gerettete Datagramme | 1 | 0 |
| Datagramme nach 120-ms-Frist verworfen | 3 | 0 |
| Sequenzablehnungen am Pi | 0 | 0 |
| Audio-Sequenzablehnungen im Fahrkorb | 0 | 0 |
| Vorwärts-Sequenzlücken lokal, alle Pakettypen | 10 | 7 |
| RTP-Pufferüberläufe | 0 | 0 |
| Linux-UDP-Empfangspufferfehler | 0 | 0 |

Zähler überschneiden sich: Treiber-Sendeversuche sind keine Zahl verlorener Sprachframes. Lokale Vorwärts-Sequenzlücken umfassen auch Steuerpakete. Leere Wiedergabepuffer sind digitale Hinweise auf Lücken und keine Messung ihrer hörbaren Gesamtdauer. Ausgehende fortlaufende RTP-Sequenzen schließen eingefügte Stille nicht aus.

Trotz der unauffälligen Sprachpuffer-Zähler ist auch LAN nicht als vollständig paketverlustfrei nachgewiesen: Der unabhängige Mitschnitt bestätigt **sieben lokale Vorwärts-Sequenzlücken Fahrkorb → Pi**, WLAN zehn. Der Pakettyp der fehlenden Datagramme ist damit nicht direkt bekannt. Sie dürfen weder pauschal als sieben verlorene Audioframes noch als reine Steuerpakete bezeichnet werden. Erfolgreiche SDK-Übergabe beweist keine Zustellung über Funk/AP. Fortlaufende RTP-Sequenzen am Hetzner-Server können diese lokalen Lücken verdecken, weil der Pi seinen eigenen RTP-Takt fortsetzt.

## Gleiche Einstellungen und tatsächlicher Netzwerkweg

Lokal PCM, 16 kHz/16 Bit/Mono, 256 kbit/s je Richtung; extern PCMA 64 kbit/s über die Hetzner-Pilotzentrale. Vollduplex; Pi-RTP-Reserve 21, Fahrkorb-Wiedergabe 17 und Pi-Mikrofon 22 Frames; jeweilige Wiedergabepuffer 32 Plätze. Pi ohne Display/Service-AP/Simulator, Web verfügbar; Fahrkorb-Einstellungen einschließlich RTC, SD und Pegeln unverändert. Kein Firmwarewechsel zwischen den beiden Läufen. Abwärts wurde eine Referenz-Audiosequenz gesendet; aufwärts lief das reale Fahrkorb-Mikrofon ohne akustisch zugeführtes Referenzsignal.

Pi94: Fahrkorb → Büro-AP → Pi-WLAN; Pi ↔ Hetzner über denselben WLAN-Adapter. Kabelgebundener Rettungszugang mit anderer IP, alle ausgewerteten Sprachpakete über wlan0. Pi97: Fahrkorb → Büro-AP → Pi-LAN; Pi ↔ Hetzner über LAN. Die Mitschnitte belegen die Schnittstellen. Der Vergleich ändert damit zugleich den lokalen Pi-Funkweg und den Internetzugang; er isoliert nicht ausschließlich den externen Internetabschnitt. Büro-Fremdverkehr war nicht kontrolliert.

Der Rettungs-SSH-Zugang über IP .90 wurde zunächst als unabhängig kabelgebunden bezeichnet. Die Erreichbarkeit allein beweist jedoch keinen LAN-Rückweg; im gespeicherten NetworkManager-Profil fehlen eigene Quell-Routingregeln. Der historische Rückweg der zusätzlichen Mitschnittabrufe ist damit nicht separat belegt. Diese Abrufe können zusätzliche WLAN-Last erzeugt haben. Die erste korrelierte Störung lag vor den zusätzlichen Bulkabrufen. Die ursprünglichen Ereignisdateien bleiben erhalten; ein gesonderter Korrekturbeleg kennzeichnet die Einschränkung. Der Testhelfer prüft künftig den tatsächlichen Rückweg und lehnt einen Bulkabruf über WLAN ab. Die Ursache ist deshalb auf den lokalen Zustell-/Treiber-/Testnetzpfad eingegrenzt, nicht einem bestimmten AP oder ausschließlich dem Funkmedium bewiesen zugeordnet.

## Gezielte Korrekturen und verbleibende Grenze

Die bereits im getesteten Fahrkorbstand enthaltene Korrektur wiederholt nur lokal abgewiesene UDP-Übergaben bei vorübergehenden Ressourcenfehlern. Geordnete PSRAM-Queue mit acht Datagrammen, Abstand mindestens 2 ms, Frist 120 ms; keine Wiederholung bereits erfolgreich übergebener Pakete. Keine blockierende Wartezeit und kein neuer Hintergrundtask. Kontextwechsel und Rufende räumen alte Einträge ab.

Die frühere 300-ms-Frischebedingung unterbrach die Vollduplex-Wiedergabe, obwohl noch gepufferte Frames vorhanden waren. Der getestete Stand lässt diese Reserve während einer Ankunftspause ablaufen; Rufstatus, Sprechfreigabe und Steuer-Watchdog bleiben wirksam. Halbduplex unverändert. Authentifizierung und Sequenzschutz wurden nicht gelockert. Die RPS-Empfangskorrektur des Pi bleibt nach OS-Neustart aktiv.

Native Tests der tatsächlichen Retry-/Freigabe-Header: 118 künstliche lokale Ablehnungspausen von 1 bis 118 ms, Reihenfolge, Fristablauf, Kapazitätsgrenze, Kontextabbruch und Timerüberlauf bestanden. Dies sind injizierte API-Ergebnisse außerhalb der Geräte, kein Funk-Verzögerungstest.

Im Pi94-Lauf bleibt eine rund **718,95 ms lange Fahrkorb→Pi-Ankunftspause** vor dem Pi-Socket. Gleichzeitig reguläre Pi-Audioausgabe, größte Pause rund 24,50 ms; externe TLS-Ankunftspause dort nur rund 72,92 ms. Lokal 58 fehlgeschlagene Sendeversuche, ein gerettetes Datagramm, drei abgelaufene Datagramme einschließlich zweier Audioframes. Vier Mikrofon-Überläufe fallen in denselben verspäteten Ankunftsschub. ENOMEM wurde bei der lokalen UDP-Endübergabe erfasst, während noch rund 70,6 kB interner Speicher frei waren; dies allein beweist keine vollständige SRAM-Erschöpfung. Funk/AP, früher Gerätetreiber und die gleichzeitige Pi-WLAN/LAN-Rettungstopologie sind hier nicht vollständig einzeln getrennt.

Größere Wiedergabepuffer können endgültig fehlende Frames nicht zurückholen. Der Reserve-Prototyp Pi 0.1.9/Fahrkorb 0.11.28 wurde deshalb zurückgezogen und **nicht aufgespielt**. Die aktiven Reserven bleiben 21/17/22. Keine Aussage, dass diese Reserve jede gemessene WLAN-Störung lückenfrei abdeckt.

## Verzögerung

Nominelle Startreserve im Abwärtsweg: (21−1)×20 + (17−1)×20 = **720 ms**; Mikrofonrichtung (22−1)×20 = **420 ms**. Gegenüber 9/9/18 Frames bedeutet das ungefähr **+400 ms abwärts**, **+80 ms aufwärts**, zusammen **+480 ms für Hin- und Rückrichtung**. Keine akustische Gesamtlatenzmessung.

Gemittelte tatsächlich gemessene Pufferverweildauer abwärts: Pi94 **738.1 ms** (RTP 407.6, Fahrkorb 330.5); Pi97 **738.5 ms** (RTP 409.2, Fahrkorb 329.3). Netzwerk, Codec, Mikrofon und Lautsprecher kommen hinzu. Retry addiert im Normalfall keine Wartezeit, bei Ressourcenstörung höchstens die begrenzte Frist bis zur Verwerfung.

## Nachtests und Abschlusszustand

| Nachtest | Referenz | RTP vermisst/zu spät | Pi-Mikrofonlücken | Fahrkorblücken | Audio lokal abgewiesen |
|---|---:|---:|---:|---:|---:|
| pi94, near | 540 s | 0/0 | 0 | 0 | 0 |
| pi94, lan | 300 s | 0/0 | 0 | 0 | 0 |
| pi97, near | 540 s | 0/0 | 0 | 0 | 0 |
| pi97, lan | 300 s | 0/0 | 0 | 0 | 0 |

Beide vollen Läufe enthalten jeweils 360000 lückenlos indizierte Quellframes; keine unerwarteten Geräte-Neustarts. Header-Mitschnitte an Pi und Server ohne Capture-Drops. Server-RTP innerhalb der ausgewerteten Fenster ohne Sequenzlöcher und Duplikate; dies allein gibt den WSS-/Akustikpfad nicht frei.

Nach den Tests: ursprüngliche Fahrkorb-Konfiguration und WLAN-Zugang wiederhergestellt, Pi im normalen LAN-Betrieb, Service-AP aus, normale Rufrichtlinie wiederhergestellt. 99 installierte Pi-Dateien und vier Systemdateien erneut vollständig gegen den privaten Auslieferungsbeleg geprüft. Private Testgegenstelle und eigener Server-Beobachter entfernt; Transferarchiv und Einzeldateien geprüft. Keine Veröffentlichung, kein Commit und keine Veränderung des produktiven Hetzner-Anwendungsimages.

Der zusätzliche Direkt-/Service-AP-Vergleich wurde auf Nutzerwunsch nach kurzem Anlauf zurückgestellt. Der Teilversuch ist **kein abgeschlossener Dauervergleich** und geht nicht in die Tabelle ein. RT3070 derzeit nicht am Pi verfügbar. Keine Freigabe für akustische Qualität, 4G, SPE oder die ESP32-Zentrale aus diesen Pi-Tests. Für den akustischen Abschluss sind später Wiedergabe und Aufnahme an beiden Enden erforderlich.

Belege: [Vergleich](../tmp/service_web23/pi97/comparison.json), [WLAN](../tmp/service_web23/pi94-full/summary.json), [LAN](../tmp/service_web23/pi97-full/summary.json), [WLAN-Störung](../tmp/service_web23/pi94/expired-send-event.json), [Neustarts WLAN-Nachtest](../tmp/service_web23/pi94-restarts-final/restart-checks.json), [Neustarts LAN-Nachtest](../tmp/service_web23/pi97-restarts-final/restart-checks.json), [abschließender Betriebszustand](../tmp/service_web23/pi97/final-state.json).
