# Akustischer Test ueber Hetzner-Pilot und weitere Eingrenzung

18.12.2026. Copyright (c) 2026 Joerg Harzmann.

Die akustischen Wege wurden ueber die wirkliche Pilot-Sprachverbindung
geprueft: private SIP-Gegenstelle bench26 auf Hetzner, Asterisk, separater
ELENA-Protokolldienst, WSS/Internet, ESP32-Zentrale und Fahrkorb. Die
positionierten Sennheiser-DECT-Schallwege schlossen Lautsprecher und
Mikrofon des Fahrkorbs in die Messung ein. Keine PSTN-/Bedieneralarmierung.
Die bestehende Firmware und deren AEC-/Notruf-Schutzbedingungen blieben
unveraendert. Ein lueckenfreier Sprachbetrieb ist weiterhin nicht nachgewiesen.

```mermaid
flowchart LR
 H["Hetzner: Testquelle / Asterisk-Mixer"] <-->|RTP| P["ELENA-Protokolldienst"]
 P <-->|WSS / Internet| Z["ESP32-Zentrale"]
 Z <-->|WLAN / UDP| F["Fahrkorbsprechstelle"]
 F <-->|"akustische Kopplung"| PC["PC / Headset"]
```

## Versuche und Messpunkte

Die Reihe 56 bestand fuenf private Rueckrufe: Downlink 24 s, Uplink 24 s
sowie je 48 s gleichzeitiger Betrieb mit Service-AP ein-aus-ein. Das sind
192 s gezieltes Testsignal plus Auf-/Abbau und Vor-/Nachlauf. Das bestehende
Internetprofil blieb Vollduplex, Cloud- und Fahrkorbprioritaet jeweils160.
Es gab keine kuenstliche Weblast. Vor jedem Fenster wurde im Leerlauf
neu gestartet und Funk-/Speicherreserve dokumentiert. Die Pruefgrenzen
(-65 dBm und 25 KiB interne Reserve vor Rufbeginn) sind nur
Vergleichsbedingungen dieses Benchmarks, keine neue Betriebsfreigaberegel.

Getrennte Referenzen fuer beide Richtungen enthielten Sprache und bekannte
Breitbandmarker. Spitzenpegel 0,08 Richtung Fahrkorb und 0,25 Richtung PC.
Die nativen Headset-Streams liefen mit 16 kHz; Systemlautstaerke, Firmware,
AEC-Parameter und Stationskonfiguration wurden nicht veraendert. Grosse
Messdateien wurden nur bei ruhender Gegenstelle geschrieben.

Neben den echten Aufnahmen wurden Kernel-Zeitstempel der privaten
Slot-1-RTP-Verbindung, TCP-Header der Buero-Verbindung und der internen
Proxy-/Protokollstrecke sowie Zentralen-/Fahrkorbdiagnosen erfasst. Der
zusatzliche Kontrolllauf 57 speicherte fuer einen 48-s-Rueckruf auch den
RTP-Audioinhalt am privaten Uebergang Asterisk/Protokolldienst. Dieser
Audiomitschnitt war auf den eigenen Testslot beschraenkt.

## Ergebnisse der stabilen Vergleichsreihe 56

| Fenster | Richtung | AP | Signalzeit | zentrale RTP fehlend / spaet | Fahrkorb leer / FIFO verworfen | Sprachband-Lueckenkandidaten down / up |
|---|---|---|---:|---:|---:|---:|
| 0 | downlink | ein | 24 s | 0 / 0 | 8 / 7 | 60 / - ms |
| 1 | uplink | ein | 24 s | 1 / 1 | 2 / 1 | - / 40 ms |
| 2 | both | ein | 48 s | 0 / 0 | 2 / 1 | 60 / 260 ms |
| 3 | both | aus | 48 s | 0 / 0 | 3 / 2 | 40 / 20 ms |
| 4 | both | ein | 48 s | 0 / 0 | 4 / 3 | 100 / 240 ms |

Alle 9600 geplanten Quellframes wurden erzeugt. An den inneren RTP-
Messpunkten gab es in den stabilen Signalzeitfenstern in beiden Richtungen
keine fehlenden Sequenznummern. Die zentralen Fehl-/Spaetzaehler und
Fahrkorbzaehler decken etwas groessere Fenster einschliesslich Vor-/Nachlauf
ab. Ein verspäteter Frame kann zugleich beim Abspieltermin fehlen; die
Zaehler duerfen nicht addiert werden.

Alle Referenzperioden waren ausrichtbar, keine Soundkarten-Callback-Fehler
und keine Empfangsuebersteuerung. Die Energieschwelle markiert Kandidaten
fuer fehlende oder stark gedaempfte Abschnitte im 20-ms-Raster. Sie ist keine
Phonemerkennung und kein Beweis, dass jede markierte Stelle als verlorene
Silbe gehoert wird.

Die zunaechst groesseren Breitband-Kandidaten im Rueckweg wiederholten sich
an fast identischen Referenzstellen um 2,84 bis 3,00 s je Periode. Dort
lagen 63-97 Prozent der Referenzenergie unter 300 Hz. Zusaetzliche Auswertung
im Bereich 300-3000 Hz reduzierte diese Fehlinterpretation. Roh- und
Sprachbandauswertung bleiben getrennt erhalten. Auch die verbleibenden
Sprachband-Kandidaten benoetigen bei Bedarf eine hoerbezogene Bewertung.

## Downlink: Wiedergabepuffer nach dem Internet-Empfang

Im ersten 24-s-Downlinkfenster wurden waehrend des Messfensters an der
Zentrale keine zusaetzlichen RTP-Unterlaeufe oder verspaeteten Frames
gezaehlt. Der Fahrkorb zaehlte dagegen acht leere Codecframes und sieben
FIFO-Verwerfungen. Die Aufnahme enthielt 80 ms breitbandige beziehungsweise
60 ms sprachbandige Energielueckenkandidaten. Nicht jedes digitale
Leerframe muss in einem aktiven Sprachabschnitt liegen.

Die Fahrkorbbeobachtung begrenzt den Codec-Abstand auf rund 20,7 ms,
die Hauptschleife auf unter 27 ms und die beobachtete AEC-Arbeit auf rund
33,7 ms. Der aktuelle 5-Frame-Wiedergabepuffer lief voll; Ankunftsabstaende
lagen ueber der regelmaessigen 20-ms-Erzeugung. Alle Audio-SDK-Abgaben der
Zentrale wurden in dieser stabilen Reihe angenommen. Eine SDK-Annahme
allein beweist keine tatsaechliche Funkzustellung.

Der Kontrolllauf 57 schliesst eine weitere Unsicherheit: Das am Server
vor dem WSS-Weg aufgezeichnete Downlink-PCM war gegen die bekannte Referenz
ohne Energieluecke und ohne Laufzeitsprung ausrichtbar (Verstaerkung nahe1).
Erst danach treten bis zur realen Fahrkorb-Aufnahme Aenderungen auf.
In diesem Kontrolllauf kamen zwei zusaetzliche RTP-Unter-/Spaetframes an
der Zentrale hinzu; deshalb ist nicht jede akustische Aenderung allein dem
Fahrkorb-FIFO zuzurechnen. Die kombinierte Evidenz stuetzt aber den lokalen
WLAN-/Empfangs-/Wiedergabepuffer als wesentlichen weiteren Engpass.

## Uplink: Ankunftsbursts vor Hetzner und Mixer-/Playout-Behandlung

Abgehende Pakete erreichten bereits die oeffentliche Hetzner-Schnittstelle
mit Pausen von rund85-135 ms und anschliessenden Bursts. Dieselben Pausen
sind auf der inneren Protokollstrecke sichtbar. Sie entstehen somit nicht
erst durch die nachgelagerte API-/Mixer-Verarbeitung. Die Zentralenschleife
lieferte Medien im Abstand von hoechstens25-29 ms; beobachtete TLS-
Schreibzeiten blieben unter8,4 ms und Transportwartezeiten unter14 ms,
ohne abgelaufene Transportframes in der stabilen Reihe. WLAN-/TCP-/WAN-
Zustellung zwischen Socket-Abgabe und Server bleibt weiter aufzutrennen.

Im Kontrolllauf 57 wurde das vom Geraet kommende PCM vor und nach dem
Asterisk-Mixer verglichen. Von225 aktiven 100-ms-Abschnitten waren215 mit
normierter lokaler Korrelation ueber0,98 zuordenbar. Vier Abschnitte waren
auch nach lokaler Zeitanpassung deutlich veraendert. Besonders die
Abschnitte um9,6-9,8 s stimmen mit Eingangspausen von115 bzw.86 ms ueberein.
Die Zuordnung schwankte um bis zu80 ms. Das zeigt einen zusaetzlichen
Ansatzpunkt in der serverseitigen Behandlung spaet eintreffender Medien,
keinen Nachweis eines allgemeinen Asterisk-Fehlers. Eine geaenderte
Jitterpufferung wurde hier nicht ungeprueft produktiv eingeschaltet.

## Service-AP: Entlastungshinweis, keine vollstaendige Abhilfe

In den drei gleich langen 48-s-Fenstern ein-aus-ein gab es im Uplink
14 / 6 / 14 Eingangspausen ueber60 ms. Die Sprachband-Kandidaten im
Rueckweg betrugen260 / 20 / 240 ms. Das ist ein Hinweis auf Entlastung ohne
Service-AP. Die Hoechstpausen und Fahrkorb-FIFO-Verwerfungen verschwanden
aber nicht. Drei kurze Fenster erlauben keine allgemeine statistische
Freigabe. Ein separater AP-Rechner koennte Ressourcen entlasten, loest aber
weder die Auswahl/Feldstaerke des Betriebs-WLANs noch automatisch die
Fahrkorb- und Mixer-Pufferprobleme.

## Kritischer Vorlauf: schwacher Empfang und Schutzabbruch

In Vorreihe55 brach der zweite Rueckruf ab. Noch vor der eigentlichen
Richtungsaufnahme fiel die Zentralen-RSSI auf etwa-81/-80 dBm. Es gab drei
fehlgeschlagene interne DMA-Allokationen zu860 Byte; die interne Reserve
fiel auf etwa9 KiB, der lokale Transport-Verwerfungszaehler stieg auf70.
Die Zentrale protokollierte aec_unavailable. Der Fahrkorb blieb im selben
Boot mit weiterlaufenden AEC-Frames und Fehlercode0; ein tatsaechlich
verriegelter AEC-Ausfall ist damit nicht belegt. Die Frische-/Verfuegbarkeits-
bedingung der Zentralen-AEC-Freigabe ist als Ausloeser plausibel.

Der Server erzeugte in diesem Zeitraum regelmaessig RTP (maximal etwa26 ms
am Downlink-UDP-Messpunkt). Abgehend fehlten im betrachteten RTP-Bereich
103 Sequenznummern; die Ankunftspause erreichte etwa2,09 s. Das ist ein
realer, sicherheitsrelevanter Stoerfall und wurde nicht als bestandener
Akustiktest gewertet. Headersequenzluecken und lokale Verwerfungen sind
nicht als unabhaengige Verluste zu addieren.

Der PC-Scan fand zwei Funkzellen derselben SSID auf Kanal1 und11, stark
unterschiedlich empfangen. Sechs anschliessende Leerlaufstarts landeten
jedoch durchgehend auf Kanal1 bei-46/-47 dBm. Ein Wechsel auf die schwache
Funkzelle im Stoerfall bleibt eine Hypothese, weil dessen BSSID/Kanal nicht
mitgespeichert war. Hier ist gezielte Assoziationsdiagnose sinnvoll; die
Schutzbedingungen wurden nicht gelockert.

## Abschluss und naechste technische Ansatzpunkte

Alle temporaeren Gegenstellen und Mitschnittcontainer wurden anhand ihrer
exakten IDs/Pruefsummen entfernt. Die uebertragenen Messarchive und jede
entpackte Datei wurden gegen die Server-Pruefsummen geprueft. Bestehende
Bediener, Anwendungsversionen, Zugangsdaten und Firmware blieben unveraendert.
Die vollstaendige oeffentliche Geraetekonfiguration wurde wiederhergestellt
und verglichen. Unabhaengige USB-Pruefung: Zentrale0.11.27/Fahrkorb0.11.16,
Leerlauf, Cloud-/Fahrkorb-/Audio-/AEC-Bereitschaft, Service-AP aktiv.
Der abschliessende Typ-3-Kontrollruf wurde im ersten Senderversuch
verarbeitet, serverseitig gespeichert und normal beendet; keine Bedieneralarmierung.

Gezielte weitere Arbeiten sind die belastbare AP-/BSSID-Zuordnung beim
Wiederanlauf, kontrollierte Pruefung der Fahrkorb-Burstpuffer und die
serverseitige Jitter-/Mixer-Behandlung mit erneuter akustischer Kontrolle.
Die bereits gebaute Fahrkorb-Pufferfassung0.11.17 blieb unuebertragen.
Die kurzen Sprachfenster ersetzen keinen anschliessenden Dauertest und
belegen weiterhin keinen lueckenfreien Notruf-Sprachbetrieb.

Messstaende: tmp/service_web23/acoustic55 (Vor-/Serverdaten), acoustic56
(Vergleichsreihe und Header-/Sprachbandauswertung) und acoustic57
(PCM-Kontrollpunkte und Abschlusspruefung). Massgeblich sind
analysis-voiceband.json, checkpoint-analysis.json und local-mixer-ncc.json;
fruehere explorative Vollband- oder nicht normierte Korrelationsausgaben
sind keine eigenstaendigen Sprachqualitaetsnachweise.
