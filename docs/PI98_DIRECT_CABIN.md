# Pi98: direkter Fahrkorb-Sprachweg über Pi als WLAN/LAN-Router

Copyright (c) 2026 Jörg Harzmann.

Status: Versuchsaufbau installiert und digitale Dauer-/Wiederanlauftests abgeschlossen. Akustische Abnahme bleibt offen.

## Aufbau

```mermaid
flowchart LR
    F[ESP32-Fahrkorb: Mikrofon, AEC, SIP/P100, PCMA]
    P[Pi 3B: integrierter Service-AP und IP-Router]
    R[Büro-Router / Internet]
    H[Hetzner-Pilotzentrale]
    W[Webverwaltung auf Pi]
    F <-->|WLAN: verschlüsseltes WSS| P
    P <-->|LAN: gleiche weitergeleitete Verbindung| R
    R <--> H
    W -->|Konfiguration und Status; keine Sprachframes| F
```

Der Fahrkorb terminiert selbst die vorhandene, zertifikatsgeprüfte WSS-Verbindung zur Pilotzentrale. SIP, P100, Operatorfreigabe und RTP/PCMA liegen im Fahrkorb. Der Pi routet die verschlüsselten IP-Pakete mittels NetworkManager-Shared/NAT. Er empfängt, dekodiert oder regeneriert keine Sprachframes in einer Zentralenanwendung. Die frühere lokale UDP-Sprachschnittstelle auf Port 42000 ist in diesem Profil abgeschaltet.

Der Pi bleibt als Netzwerkgerät erforderlich. Ein Ausfall des Pi oder des AP unterbricht die Internetverbindung. Ein Stopp der Web- und Verwaltungsdienste soll dagegen eine laufende Sprachverbindung nicht unterbrechen; dies wird gesondert gemessen.

## Zugang und Verwaltung

- Büro-LAN: http://192.168.1.49:8080/
- Service-WLAN: `ELENA-Service`; Pi/AP: `192.168.77.1/24`.
- Webverwaltung im Service-WLAN: http://192.168.77.1:8080/
- Fahrkorb: `192.168.77.53`, Gateway/DNS `192.168.77.1`.
- WLAN- und Web-Zugänge werden aus dem bisherigen Aufbau übernommen. Kennwörter und Pilot-Token stehen nicht in diesem Bericht.
- Der integrierte Pi-WLAN-Adapter stellt den AP bereit, `eth0` ist der Internetweg. Der RT3070 wird nicht benötigt.

Die Weboberfläche zeigt Verbindungs-, SIP/P100-, RTP- und Wiedergabepufferstatus. Sie ermöglicht Kontrollruf, Vollduplex/Halbduplex, maximale Gesprächsdauer, Pilot-Hostname/Gerätekennung/Token, P100-Kennung, Mikrofon-/Lautsprecherpegel und Fahrkorb-Neustart im Leerlauf. Nach jeder gespeicherten Konfigurationsänderung ist der Fahrkorb neu zu starten; eine weitere Speicherung vor diesem Neustart wird abgewiesen, damit Teiländerungen nicht überschrieben werden. Die AP-Zugangsdaten bleiben für diesen fest definierten Vergleichsaufbau unverändert; die Netzwerkseite zeigt den Zustand an.

Bei aktivem oder anstehendem Notruf sowie veraltetem Fahrkorbstatus sind Konfiguration und Neustart gesperrt. Der Fahrkorb prüft die Sperre nochmals im Audio-/Steuerungsbesitzer, bevor er einen Verwaltungsauftrag ausführt. Eine Netzunterbrechung erlaubt keinen Verwaltungsneustart über einen veralteten Status.

## Portierung und Puffer

Dediziertes Firmwareziel `fahrkorb_132_direct98`, Version `0.12.0-direct98`. Der normale Fahrkorb-/Zentralenbuild bleibt separat erhalten. Der tatsächliche bisherige portable Pi-Sprachkern wird übernommen; seine SIP/P100-/Operator-/Medienregeln werden nicht durch eine vereinfachte Testgegenstelle ersetzt. Größere Arbeitsdaten und der Sprachkern liegen in PSRAM, DMA/AEC bleiben in ihrer vorhandenen Verarbeitung. HTTP-Verwaltung läuft mit niedriger Priorität und verwendet eine begrenzte Statuskopie.

Sprache läuft in beiden Richtungen als PCMA mit 64 kbit/s. Die PCM-Schnittstelle mit 256 kbit/s zwischen Fahrkorb und Pi entfällt. Beibehalten werden 21 RTP-Vorlaufframes und 17 Fahrkorb-Wiedergabeframes. Die nominale Reserve zusammen beträgt etwa 720 ms; eine tatsächliche akustische Ende-zu-Ende-Latenz ist damit noch nicht gemessen. Der frühere zusätzliche Mikrofon-Vorlauf im Pi (420 ms) entfällt. Für die Blocktaktung von 32-ms-AEC und 20-ms-RTP erhält der Fahrkorb eine Mikrofon-Anfangsreserve von drei Frames, nominell 40 ms. Diese speichert die ersten Sprachframes bis zur Freigabe und wird getrennt von tatsächlichen Mikrofonunterläufen gezählt.

Beim ersten Probelauf wurden trotz vollständiger RTP-Sequenzen Wiedergabepufferlücken gefunden: Die neu eingeführte ESP32-Medienplanung verwarf bei kurzen Hauptschleifenverzögerungen Frames und verschob den Takt. Die korrigierte Planung behält das absolute 20-ms-Raster bei, begrenzt das Nachholen auf vier Frames pro Schleifendurchlauf und verwirft ausschließlich Rückstand jenseits der 160-ms-Sendefrist. RTP- und Lautsprecherpuffer wurden dafür nicht vergrößert. Die ursprüngliche Messung und die tatsächlichen BIN-Rückleseprüfungen bleiben archiviert.

## Prüfungen und Grenzen

Die digitalen Prüfungen verwenden ausschließlich eigene private Pilot-Testverbindungen. Verwaltungsänderungen sind bei aktiven oder anstehenden Rufen gesperrt. Es werden keine öffentlichen Telefonziele angewählt und keine vorhandenen Operatoren verändert.

Durchgeführt wurden der korrigierte Sprach-/Verwaltungsstopp-Probelauf, 24 Sprachfenster mit je 300 s (7200 s Netto-Referenzsprache), ein 540-s-Langruf, echte Pi- und Fahrkorb-Neustarts mit P100-Nachprüfung sowie ein 120-s-Sprachruf nach Wiederherstellung der normalen 180-s-Rufgrenze. Ein zweistündiger Dauerlauf aus Einzelrufen ist kein einzelnes zweistündiges Gespräch.

Die unabhängige Gegenstelle erzeugt indizierte Referenzframes; Fahrkorb-Zähler und Metadaten auf dem Pi und Server ergänzen die Messung. Der Pi-Mitschnitt enthält nur Paketkopf-/Zeitdaten, keine entschlüsselten TLS-Inhalte oder Zugangsdaten. Er soll die Weiterleitung desselben TCP-Datenstroms zwischen WLAN und LAN belegen.

Ein Headset für akustische Aufnahme steht nicht zur Verfügung. Die Tests können Paket-/Pufferfehler und Wiederanlauf belegen, aber weder Hörqualität, Echo noch tatsächlich abgeschnittene Silben akustisch abnehmen. Die physische Tasterauslösung des neuen Direktprofils wurde in dieser automatischen Messreihe nicht vor Ort betätigt. SPE und produktives 4G werden durch diesen Aufbau nicht geprüft. Der Vergleich zur Pi-Relaislösung ändert gleichzeitig den lokalen Transport und den Ort der Sprachverarbeitung; er ist kein isolierter Test eines einzelnen Faktors.

## Abgeschlossene Ergebnisse

| Zweistundenvergleich | Pi94: Relay/WLAN | Pi97: Relay/LAN | Pi98: direkt/AP+LAN |
|---|---:|---:|---:|
| RTP beim Wiedergabetakt vermisst | 0 | 0 | 78 |
| RTP zu spät verworfen | 0 | 0 | 0 |
| RTP-Pufferüberläufe | 0 | 0 | 4 |
| Mikrofon-Pufferlücken | 20 | 0 | 0 |
| Fahrkorb-Wiedergabepufferlücken | 6 | 0 | 0 |
| Mikrofon-Pufferüberläufe | 4 | 0 | 0 |
| Uplink-RTP-Sequenzlücken, vor Asterisk | — | — | 90 |

Beim Relay werden Mikrofonpuffer am Pi, im Direktbetrieb am Fahrkorb gemessen. Die Fehlerzähler liegen damit an unterschiedlichen Stellen; im Direktbetrieb entfällt die bisherige lokale PCM-/UDP-Strecke vollständig. Fortlaufende RTP-Sequenzen allein schließen weiterhin eingefügte Stille nicht aus. Die alten Relay-Läufe enthielten außerdem zehn (WLAN) beziehungsweise sieben (LAN) lokale Vorwärts-Sequenzlücken über alle Pakettypen; ihr Audioanteil war nicht direkt belegt. Die neue Uplink-Rohkorrelation wird in der Tabelle nur für den Direktlauf angegeben (— = hier nicht neu ausgewertet).

| Direkt-Nachtest | Referenz | RTP vermisst/zu spät | Mikrofonlücken | Wiedergabelücken |
|---|---:|---:|---:|---:|
| Verwaltungsstopp/-start | 120 s | 0/0 | 0 | 0 |
| Langruf | 540 s | 0/0 | 0 | 0 |
| Nach echten Neustarts und Normalrichtlinie | 120 s | 0/0 | 0 | 0 |

Direkt-Dauerlauf: 360000 lückenlos indizierte Referenzframes; am Gegenüber 90 fehlende Uplink-Sequenzen vor Asterisk, 0 an der nachgelagerten Testgegenstelle. WSS-Sendefehler 0, abgelaufene Sprachframes 0, Queue-Verwerfungen 90, ausgelassene Taktframes 0. I2S-Fehler RX/TX 0/0. Kein unerwarteter Neustart und kein WSS-Generationswechsel in den ausgewerteten Sprachfenstern.

Kleinste beobachtete interne freie Heapmenge: 35168 Byte; kleinster größter freier Block: 21492 Byte. Kleinste Haupttask-Stackreserve: 2756 Byte. Dies sind beobachtete Werte dieses Aufbaus, keine garantierten Reserven für zusätzliche Funktionen.

Gewichtete gemessene Pufferverweildauer abwärts: RTP 408.9 ms + Fahrkorb 332.7 ms = 741.6 ms. Nominale Abwärts-Startreserve bleibt 720 ms. Neue Mikrofon-Anfangsreserve nominell 40 ms; größter gezählter Aufbauvorgang 41.0 ms. Das ist keine akustische Gesamtlatenz.

Testcontroller: 3 protokollierte Wiederholungen einer reinen USB-Statusabfrage im abgeschlossenen Zweistundenlauf. Ein früherer Lauf war wegen einer unvollständigen USB-Antwort abgebrochen worden; seine Teilfenster werden nicht in die 7200 s eingerechnet. Alle ursprünglichen Teilmessungen bleiben archiviert.

Eine Windows-Dateisperre erforderte einen Neustart des Testcontrollers bei unveränderter Gerätefirmware. Sechs bereits vollständige 300-s-Fenster wurden übernommen, das angebrochene Fenster ausgeschlossen und anschließend 18 vollständige Fenster gemessen. Die 7200 s sind daher zusammengefasste Netto-Referenzzeit mit dokumentierter Controller-Unterbrechung; kein ununterbrochener Zweistundenruf. Das Gerät behielt seinen WSS-Kontext bei.

Es verbleiben Wiedergabe-Deadlinefehler. Ein leerer Lautsprecherpuffer und fehlende RTP-Frames sind unterschiedliche Zähler: Der RTP-Puffer kann Ersatzstille liefern, während der nachgelagerte Lautsprecherpuffer weiterhin gefüllt ist. Im selben Ereignis verdrängte die Sendewarteschlange 90 Uplink-Frames; die rohe RTP-Messung vor Asterisk bestätigt die Sequenzlücke. Fortlaufende Sequenzen an der Testgegenstelle hinter Asterisk verdecken diese Verluste. Ein Lautsprecher-Unterlaufzähler von null belegt daher keine lückenlose Sprache. Die Direktlösung ist mit diesen Restfehlern nicht als störungsfrei freigegeben.

Korrelierte Störung: Referenz-RTP auf dem Server weiter regelmäßig (größte Pause im untersuchten Ausschnitt 24.76 ms); Uplink-TCP-Pause am Pi 1944.10 ms, Uplink-RTP-Pause auf dem Server 1987.53 ms. Betroffene Downlink-Bytebereiche wurden wiederholt sowohl am Pi-LAN-Eingang als auch am WLAN-Sendepfad beobachtet. Die gemessene Pi-Weiterleitung dieser Pakete lag bei 75.6 bis 111.0 µs. Das grenzt einen lokalen Zustell-/TCP-Empfangspfad ein, trennt jedoch AP-Treiber, Funk und ESP32-Empfang noch nicht einzeln. Der Mitschnitt am WLAN-Sendepfad beweist keine tatsächliche Funkzustellung. [Ereignisbeleg](../tmp/service_web23/pi98/rtp-event-1797850529018545700/interpretation.json).

Die Sendefehler-/Fristzähler erfassen die Übergabe an den TLS-/TCP-Stack, keine fristgerechte Netzzustellung. Bereits angenommene TCP-Daten können anschließend durch Wiederholungen aufgestaut werden.

Pi-OS-Neustart und Fahrkorb-Neustart sind anhand neuer Boot-ID beziehungsweise zurückgesetzter Fahrkorb-Laufzeit belegt. P100-Prüfungen nach Aktualisierung, Dauerlauf, Neustarts und zum Abschluss erfolgreich. Beim Verwaltungsstopp blieb derselbe direkte Sprachruf mit gleicher WSS-Generation und Medienepoche bestehen. Der Router selbst wurde während eines Sprachrufs nicht ausgeschaltet.

Weiterleitung im Paketkopf-Mitschnitt: 459826 übereinstimmende TCP-Datenpaketkopf-Paare aufwärts und 459869 abwärts über wlan0/eth0, keine lokale UDP-Sprachschnittstelle. Paketkopfgleichheit belegt die Weiterleitung desselben verschlüsselten Datenstroms; sie ersetzt keine akustische Messung.

Abschluss: 101 installierte Pi-Dateien und 4 Systemdateien vollständig geprüft; fertiges ARMv7-Laufzeitartefakt und drei Fahrkorb-BINs geprüft. Pi-Service-AP und direkter Sprachmodus bleiben aktiv, normale Rufgrenze 180 s. Private Pilot-Testgegenstelle und eigener Beobachter entfernt, Archiv- und Einzeldatei-Prüfsummen kontrolliert. Hetzner-Anwendungsimage und Sprachmodul unverändert. Kein Commit, Push oder öffentliches Release.

Geprüfte Buildkennungen: Pi-Laufzeit `cd70de959960959ade2cb7ae60f6dd038774e7709ff025f8e89fbad7a8540ffb`, Fahrkorb `f72e7a5211290eb0a3013f91b122f3a3eb4bf957ceaf4c0d9d148043d6e42c1e`.

Belege: [RTP vor Asterisk](../tmp/service_web23/pi98/server-raw-rtp-summary.json), [Vergleich](../tmp/service_web23/pi98/comparison.json), [Dauerlauf](../tmp/service_web23/pi98-full/summary.json), [Verwaltungsstopp](../tmp/service_web23/pi98-smoke/summary.json), [Neustarts](../tmp/service_web23/pi98-restarts-final/restart-checks.json), [Weiterleitung](../tmp/service_web23/pi98/nat-header-proof.json), [Abschlussprüfung](../tmp/service_web23/pi98/installed-final-verification.json).
