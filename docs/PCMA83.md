# PCMA83: Vier ESP32-Profile mit 64 kbit/s

Gemessen: Zentrale 0.11.35, Fahrkorb 0.11.23. Beide Firmwares wurden über den vorgeschriebenen Buildweg erstellt und für Bootloader, Partitionstabelle und Anwendung vollständig zurückgelesen. Fertige BINs und Rücklesedaten bestehen die Herkunfts- und Artefaktprüfungen. Vollständige Sicherungen beider konfigurierten Flash-Bereiche liegen privat vor.

Beide ESP32 am Büro-AP; Service-AP je Profil, ohne verbundene Service-AP-Clients. Gleiche Hetzner-Pilotgegenstelle, identische Audiosequenzen, Vollduplex, je 180 Sekunden Audio / 9.000 Quellframes. Zähler umfassen den kurzen Vor-/Nachlauf. Notruf bleibt in jedem Profil aktiv. Heap-Walks erfolgen ausschließlich außerhalb der Gespräche.

| Profil | SRAM frei Leerlauf KiB | Live-Stichproben min–max KiB | SDK-Summe Regionsminima KiB | Reservierungen fehlgeschlagen* | RTP verloren / spät | Unterläufe Zentrale / Fahrkorb | Versand abgelehnt Zentrale / Fahrkorb |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard: Display, AP, Web-UI | 27.8 | 26.1–29.1 | 1.5 | 13 | 0 / 0 | 1 / 5 | 4 / 0 |
| Nur Web-UI | 67.7 | 62.1–69.5 | 36.3 | 0 | 6 / 6 | 0 / 0 | 0 / 0 |
| AP + Web-UI, ohne Display | 61.4 | 59.2–63.2 | 0.9 | 0 | 10 / 10 | 3 / 6 | 4 / 0 |
| Ohne Display, AP und Web-UI | 72.6 | 63.2–73.5 | 11.8 | 0 | 13 / 13 | 0 / 1 | 0 / 0 |

*Seit der Leerlaufaufnahme, einschließlich Aufbau und Beendigung. Die SDK-Spalte summiert die Mindestwerte einzelner Speicherregionen seit Profilstart. Diese können zu verschiedenen Zeiten entstanden sein und sind kein Nachweis einer gleichzeitig so geringen Gesamtreserve. Die Live-Stichproben liegen etwa zehn Sekunden auseinander. Siehe [Espressif](https://docs.espressif.com/projects/esp-idf/en/v5.3.1/esp32s3/api-reference/system/mem_alloc.html#_CPPv431heap_caps_get_minimum_free_size8uint32_t). Es handelt sich um freien internen Heap, nicht um PSRAM. Unterläufe und RTP-Zähler überlappen sich und dürfen nicht addiert werden; ein zunächst verlorener Frame kann später zusätzlich als verspätet gezählt werden. Versandablehnungen sind lokale Treiber-/Socketfehler und beweisen keine Funkverluste.

## Detailzähler

| Profil | RTP Überlauf | Mikrofon verworfen Zentrale | Wiedergabe verworfen Fahrkorb | Mikrofon verworfen Fahrkorb | Empfangsqueue verworfen Zentrale / Fahrkorb |
|---|---:|---:|---:|---:|---:|
| Standard: Display, AP, Web-UI | 0 | 0 | 0 | 0 | 0 / 0 |
| Nur Web-UI | 0 | 0 | 0 | 0 | 0 / 0 |
| AP + Web-UI, ohne Display | 0 | 0 | 1 | 0 | 0 / 0 |
| Ohne Display, AP und Web-UI | 0 | 0 | 0 | 0 | 0 / 0 |

## Bewertung

Die Umstellung verringert die lokale Sprachdatenrate von 256 auf 64 kbit/s je Richtung. Die authentifizierten Stationsdatagramme schrumpfen von 682 auf 202 Byte. Im Standardprofil bestehen jedoch Reservierungsfehler für internen DMA-fähigen Speicher; die dekodierten Aufrufketten führen über esp_coex_common_malloc_internal_wrapper / esf_buf_alloc_dynamic / ieee80211_alloc_tx_buf in die WLAN-Sendepufferverwaltung. Betroffen sind loopTask, elena_voice und tiT, mit Anforderungen von 380 bis 1.038 Byte. Das sind fehlgeschlagene Reservierungen und keine nachgewiesenen SRAM-Bitfehler.

Ohne Display gibt es in dieser Reihe keine Reservierungsfehler. Dennoch treten auch ohne Display und im vollständig reduzierten Profil weiterhin RTP-Fristverluste und teilweise lokale Wiedergabeunterläufe auf. Die Transport-/Pufferprobleme sind damit durch PCMA allein nicht behoben. Ein einzelner fehlerfreier Kurzlauf wäre keine Zuverlässigkeitsfreigabe. Frühere PCM-Messungen stammen von anderen WLAN-Zeitpunkten und sind kein isolierter Codec-Wirkungsnachweis.

## Funktion und Format

Bidirektionale Sprachverarbeitung über echte private Pilot-Testanrufe funktionierte vor und nach einem Fahrkorb-Neustart. Während aller vier Profilgespräche blieben Verbindung und Medien-Epoche bestehen; Simulator-Halt und die Sperre störender Diagnose-/Profiländerungen wurden geprüft. Der P100-Typ-3-Abschlusstest wird separat protokolliert.

PCMA: 8 kHz, 8 Bit, 160 Audiobytes pro 20 ms, 64 kbit/s je Richtung auf beiden Verbindungen. Stationsprotokollversion 3 verwendet 162 Nutzbytes einschließlich Medien-Epoche; I2S, Mischer und Echokompensation bleiben intern bei 16 kHz. Unabhängige Filterzustände je Gegenstelle und Richtung werden bei Epochen- und Sitzungswechsel zurückgesetzt. HMAC, Schlüssel und Sitzungsprüfungen bleiben erhalten.

Das vorhandene Pi-Image spricht weiterhin das bisherige PCM-Stationsformat. Vor einem direkten Vergleich mit PCMA83 muss der Pi-Port samt Image auf denselben Codec und dieselbe Protokollversion angepasst werden.

## Aufnahmen und Testquelle

Die Pilotgegenstelle protokolliert je Profil exakt 9.000 Quellframes, keine Taktlücken und keine fehlenden RTP-Sequenzen im dort empfangenen Rückkanal. Die PC-Aufnahme meldet in allen vier Fällen keine Über-/Unterläufe. Das schließt spät eintreffende Frames oder eingesetzte Stille entlang des gesamten Sprachwegs nicht aus. Ein zusätzlicher UDP-Kernelmitschnitt wurde in dieser Reihe nicht aufgezeichnet; ausgewertet werden die tatsächlich vorhandenen Gegenstellenprotokolle.

| Profil | Fehlende-Energie-Kandidaten Richtung Fahrkorb ms | Richtung Pilot ms | Globale Ausrichtung Rückkanal brauchbar |
|---|---:|---:|---|
| Standard | 100 | 560 | nein |
| Nur Web-UI | 0 | 60 | ja |
| AP + Web-UI, ohne Display | 400 | 780 | ja |
| Ohne Display, AP, Web-UI | 40 | 240 | ja |

Automatische Kandidaten aus dem Vergleich bekannter Sequenzen, keine abschließende Sprachqualitätsbewertung. Natürliche Stille kann RTP-Aussetzer verdecken. Die globale Rückkanal-Ausrichtung im Standardprofil war nicht brauchbar; dort ist die lokale Periodenauswertung besonders vorsichtig zu bewerten. Der Service-AP-Durchlauf zeigt auch akustisch deutlich mehr Kandidaten. Ein einzelner Durchlauf belegt keinen kausalen AP-Effekt. [Aufnahmeauswertung](../tmp/service_web23/pcma83/recorded-path-analysis.json).

## Nachweise und Betriebsstand

[Messdaten](../tmp/service_web23/pcma83/summary.json), [CSV](../tmp/service_web23/pcma83/profiles.csv), [Wiederanlauf](../tmp/service_web23/pcma83/smoke.json), [P100-Abschlusstest](../tmp/service_web23/pcma83/final-type3-check.json). Private Sicherungen, Register und Buildbelege bleiben außerhalb des Repositorys.

Nach der Messreihe wurde der ursprüngliche Betriebsstand Zentrale 0.11.32 / Fahrkorb 0.11.22 mit ursprünglicher Konfiguration wiederhergestellt und bytegenau zurückgelesen. [Betriebsstandprüfung](../tmp/service_web23/pcma83/operating-restored.json), [P100 nach Wiederherstellung](../tmp/service_web23/pcma83/final-type3-operating.json). PCMA bleibt ein dokumentierter Teststand.

Die Tabelle gilt dem archivierten Messbuild 2bfc7383ca47a0eb5490332f16cf80762aceb5902b6328fb87f6f72e461cbf42. Danach wurden im Arbeitsbaum ausschließlich drei ursprüngliche UTF-8-Webfehlermeldungen wiederhergestellt; Audio-, Steuerungs- und Prioritätscode sind gegenüber dem Messstand unverändert. Vor einer neuen Auslieferung ist ein neuer Build mit aktuellen Belegen erforderlich.
