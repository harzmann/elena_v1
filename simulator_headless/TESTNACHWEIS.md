# Softwareprüfung – Headless 1.5.2

Stand: 16. Dezember 2026. Copyright © 2026 Jörg Harzmann.

## Erweiterung 1.5.2: begrenztes Schreibjournal und unabhängige Liveansicht

37 automatisierte Headless-/Protokolltests unter Linux bestanden. Neue Prüfungen umfassen gemischte alte TEXT- und komprimierte BLOB-Einträge,
bytegleichen UTF-8-Replay, Wiederanlauf, Rückstellung und erneute Übertragung,
logische Kapazitätsgrenzen sowie einen zunächst durch einen Leser blockierten
Checkpoint mit anschließender vollständiger WAL-Freigabe. Ein festgeschriebener
Datensatz bleibt dabei erhalten; synchronous=FULL wird ausdrücklich geprüft.

Die Liveabfrage wird auf aktuelle Modellzeit, unveränderte Telemetriezähler und
Logwarteschlange, Pause, Authentifizierung, Grenzen und den Ausschluss realer
Quellen geprüft. Die Messungen am physischen Gerät werden zusätzlich in einem separaten Messbericht dokumentiert.

## Erweiterung 1.4.0: bestätigte Sammelübertragung

Prüfstand 16. Dezember 2026 vor der Installation auf dem Pi:

- 32 Headless-/Protokolltests unter Linux bestanden, einschließlich begrenzter
  Pakete für alle 16 Geräte, unveränderter Reihenfolge und Neustartfestigkeit.
- Lastspitze mit 1.024 Meldungen über 16 Geräte und absichtlich verzögertem
  Schreiber: alle UUIDs unverändert bestätigt, keine Verluste; Netzversand erst
  nach Abbau der RAM-Warteschlange auf höchstens 128 wartende Ereignisse.
- Dynamische faire Zuteilung bei ungleichen Rückstaumengen: alle 16 Geräte
  vor einem zweiten Paket desselben Geräts bedient; weiterhin nur ein Sender pro Gerät.
- Gemeinsamer Commit gibt zuerst bestätigte Kapazität frei; keine falsche Überlaufzählung.
- Späte HTTP-Bestätigung während des Beendens wird noch vom Schreiber verarbeitet.
- Verlorene, unvollständige und vertauschte Sammelbestätigungen geben keine
  Meldungen frei. Erneute Übertragung verwendet dieselben Ereigniskennungen.
- Atomare Paketabweisung fällt auf Einzelprüfung zurück; keine pauschale
  Rückstellung gültiger Nachbarmeldungen.
- Vollständige aktuelle Backend-Regression: 148 bestanden, 2 übersprungen.
- Drei zusätzliche Sammeltests auch mit PostgreSQL 17 bestanden: vollständiger
  Commit/Deduplizierung, Rollback bei Konflikt, Authentifizierung und Grenzen.
- Drei Tests am fertig gebauten ZIP bestanden: native Übersetzung, tatsächlicher
  Programmeinstieg mit 16 Aufzügen, Wiederanlauf nach abruptem Ende, Manipulationsschutz.
- React-Produktionsbuild mit eingebettetem unverändertem ELENA-Logo; finale
  HTML-/JS-Identitäten und sämtliche Paketdateien durch den privaten Gate geprüft.

Die folgenden Abschnitte halten die bisherigen Nachweise und deren jeweiligen
Prüfumfang fest. Ein realer 24-Stunden-Lauf ist weiterhin nicht abgeschlossen.

## Anzeigeergänzung 1.1.1

Aufzugskacheln und Detailansicht zeigen die konfigurierte Protokollart mit eigenem
Symbol, lesbarer Bezeichnung und Farbe. Die Kennzeichnung bleibt auch bei
unterbrochener Verbindung sichtbar. Sie bezeichnet den Erfassungsweg; die
Weiterleitung an ELENA erfolgt für alle vier Wege über HTTPS.

## Durchgeführt

Version 1.1.0 ergänzt Telemetrie V2, lesende Protokolladapter, eigene Emulatoren,
Zuordnungsprofile und eine persistente Rückstellung abgelehnter Meldungen.
Der Simulationskern ist unverändert. Die langen Kernläufe und bisherigen
Oberflächenprüfungen unten stammen aus den vorherigen Versionen und werden
ausdrücklich nicht als erneute Prüfung aller neuen Erfassungswege ausgegeben.

Prüfumgebung: Linux x86_64 in einem lokalen Docker-Testcontainer, Python 3.11,
GCC 12; UI-Build mit Node.js 22.24, React 19.3.1 und Vite 8.4.4. Der Container
verwendet keine produktiven Gerätetoken und überträgt nicht an eine reale ELENA-Anlage.

### Headless-Funktionstests

26 automatisierte Headless-/Protokolltests bestehen. Die 13 bisherigen Funktionstests
werden weiter ausgeführt, ergänzt um 7 Protokolltests und 6 V2-Labortests. Schwerpunkte:

- 16 getrennte Instanzen; unabhängiges Pausieren und Beenden.
- Tagesbetrieb ohne gültige Uhrzeit gesperrt; Dauerbetrieb läuft weiter.
- Profile nur bei Stillstand änderbar; doppelte ELENA-Geräte-IDs abgelehnt.
- Neue Laufkennung nach Neustart; alte Pufferdaten behalten ihre Identität.
- Begrenzter Puffer, Überlaufzähler und begrenzte Historie.
- Abruptes Prozessende nach SQLite-Commit: Datensatz bleibt erhalten.
- Keine Wiederverwendung quittierter Pufferzeilen-IDs.
- Persistente Verlustzähler und vollständige Start-/Ende-Personenereignisse.
- Pause wird mit Geschwindigkeit null gemeldet; Beenden beginnt eine neue
  Zählerepoche, sodass der zurückgesetzte Fahrtenzähler nicht als Rücklauf erscheint.
- HTTPS-Pflicht, Parameterprüfung, Webanmeldung, Schutz gegen fremde Schreibanfragen.
- Lokaler TLS-Testserver mit 16 getrennten Gerätetoken und Validierung gegen
  das echte ELENA-Pydantic-Telemetrieschema.
- Verlorene Serverantwort nach Annahme: identischer Datensatz wird erneut gesendet.
- HTTP 200 ohne `accepted: true` gibt den Puffereintrag nicht frei.

### Neue Erfassungswege und Server

- 16 parallele Quellen im gemischten Direkt-/Modbus-/BACnet-Betrieb; echte TCP-
  beziehungsweise UDP-Endpunkte, Validierung gegen das V2-Serverschema.
- Unabhängige Bytevektoren für Modbus-Lesen und BACnet ReadProperty/Who-Is.
- BACnet ReadPropertyMultiple und unbestätigte COV-Änderungsbenachrichtigung.
- CAN-SDO-Upload und abgelehnter Download, Frame-Kodierung sowie vollständiger
  Client-/Serveraustausch über ein lokales Datagramm-Socketpaar.
- Keine Übernahme der Simulatorwahrheit bei Kommunikationsausfall; ungültige
  Türwerte werden verworfen. Reale Erfassung startet keinen Simulationskern und
  lehnt Steuer- beziehungsweise Fehlerbefehle ab.
- V1-Konfigurationsübernahme ohne geänderte Identitäten, persistente Rückstellung
  und unveränderte Wiederaufnahme abgelehnter Meldungen; V2-Fähigkeitsprüfung,
  V1-Übertragung an ältere Gegenstelle.
- Vollständige Backend-Regression: **130 bestanden, 2 übersprungen**. Darunter
  zehn V2-Tests zu V1-Digestidentität, Duplikaten, Punktqualität, Offline-Zuständen,
  Herkunftskennzeichnung, Bewegung ohne Geschwindigkeit, Zählerepochen und
  grober Zählerauflösung. Die beiden übersprungenen Tests benötigen eine andere
  Datenbank-/Dienstumgebung; sie sind keine zusätzlich bestandenen Tests.
- Webzentrale: TypeScript-Prüfung und Produktionsbuild mit finaler Artefaktprüfung.
- Browserprüfung der neuen Quellkonfiguration: leeres reales Profil abgelehnt,
  eigene Zuordnung gespeichert, reale Ansicht ohne simulierten Schacht und
  Konfiguration bei 390 Pixel Breite ohne Seitenüberlauf; keine JavaScript-Fehler.

Die Docker-Umgebung unterstützt kein vcan-Gerät. Ein echter SocketCAN-Buslauf,
Heartbeat-/EMCY-Auswertung als eigene Ereignisse, ein unabhängiger BACnet-/CAN-
Konformitätstest sowie der Anschluss einer realen Herstellersteuerung sind offen.
Es werden keine vollständige Profilkonformität oder Hardwarefreigabe behauptet.

### Simulationskern

Deterministischer Dauerlauf: **16 Aufzüge × 24 simulierte Stunden**, alle drei
Verkehrsprofile verteilt, Dauerbetrieb, Auslastung Stark. Ergebnis:

| Kennzahl | Ergebnis |
|---|---:|
| Abgeschlossene Personenfahrten | 135.212 |
| Ausgelesene Personenereignisse | 1.987.999 |
| Verlorene Personenereignisse | 0 |
| Verwaiste Personen/Rufe nach Abschalten der Ankünfte und Abarbeitung | 0 |
| Speicher je Simulationsinstanz im Prüfbuild | 11.664 Byte |

Während des Laufs geprüft: Schachtgrenzen, Türgrenzen, acht Personen maximal,
keine Bewegung bei offener Tür, keine Türpassage während der Fahrt,
Überlastsperre und Vereinigung der Rufmasken.

Zusätzlich besteht die vorhandene Personenmodell-Regression mit **60.021.512
Assertions**. Die drei Tagesprofil-Dauerläufe befördern 3.087 / 3.070 / 3.136
Personen ohne unterdrückte Ankünfte. Der bestehende Pico-Kern wurde nicht verändert.

### Oberfläche und Paket

- React-Produktionsbuild: lokales JavaScript/CSS, keine CDN-Abhängigkeit.
- Eigene Konfigurationsseite geprüft: Öffnen aus der Liveansicht, Wechsel zwischen
  Aufzügen, Sperre bei laufender Simulation, Beenden nur des ausgewählten Aufzugs,
  Speichern von Wohnhaus/Normal/Tagesverlauf und Wiederaufruf nach Rückkehr zur Flotte.
- Responsive Konfiguration bei 390 und 320 Pixel Breite geprüft: einspaltige Felder,
  mindestens 15 Pixel Schrift in Auswahlfeldern und kein horizontaler Seitenüberlauf.
- Im Browser geprüft: Flottenansicht, Beenden eines einzelnen Aufzugs,
  Freigabe der Einstellungen, Speichern von Büro/Stark/Dauerbetrieb, erneuter
  Start und Konfiguration des Übertragungsintervalls. Keine JavaScript-Konsolenfehler.
- Vorhandene zehn Binäridentitäts-Regressionstests bestehen weiterhin.
- Releaseweg prüft den vollständigen finalen ZIP-Inhalt, kanonische Quellen,
  HTML-/JavaScript-Identitäten und sämtliche Datei-Prüfsummen.
- Drei zusätzliche Pakettests: Quellpaket entpacken und nativ bauen, den echten
  Programmeinstieg mit 16 Aufzügen starten und nach abruptem Prozessende erneut
  starten, Installations-Vorprüfung sowie Ablehnung veränderter CSS-/Bibliotheksdateien.
- ARMv6-Übersetzung des nativen Quellmoduls als Objekt geprüft (`Tag_CPU_arch: v6`).
  Das ersetzt keinen Laufzeittest auf einem Pi. Die ausgelieferte Anwendung baut
  ihre fertige native Bibliothek auf dem Pi selbst und prüft diese vor dem Start.

## Physischer Raspberry Pi 1 B

Am 16. Dezember 2026 war der provisionierte Pi unter `elena-lab.local` erreichbar.
Die bestehende Version 1.2.0 übertrug V2-Meldungen aller 16 Geräte an ELENA,
jedoch langsamer als neue Meldungen entstanden. Ausgangsstand: 13.194 Meldungen,
30.602.476 Nutzbytes bei 33.554.432 Byte Grenze, keine verworfenen Meldungen,
keine RAM-Verluste und keine zur Prüfung zurückgestellten Meldungen.

Zum Schutz der Daten wurden alle Simulationen vorübergehend pausiert und das
zusätzliche Meldeintervall von 5 auf 60 Sekunden gesetzt. Es wurden weder
Puffereinträge gelöscht noch Ereigniskennungen verändert. Der Installationstest
von 1.4.0 erfolgt nach der Paketfreigabe; seine konkreten Messwerte werden im
separaten Betriebsnachweis dokumentiert. Das Update startet neue Simulationsläufe,
der dauerhaft gespeicherte Ausfallpuffer bleibt bestehen.

Offen bleiben insbesondere 24 Stunden realer Dauerbetrieb, Langzeitverhalten der
SD-Karte, vollständige 20-ms-Taktgarantie unter jeder Nachsendelast und der Anschluss
realer Herstellersteuerungen. Die Prüfung virtueller Protokolle ersetzt keine
unabhängige BACnet-/CAN-Konformitäts- oder Hardwarefreigabe.

## Erweiterung 1.6.0 · Sniffer und Service-AP · 17.12.2026

- 48 Tests unter Linux im isolierten Entwicklungscontainer erfolgreich,
  einschließlich 11 neuer Sniffer-/AP-Prüfungen. Native Simulationsbibliothek
  für diesen Test mit `build_native.py --development` gebaut.
- Neue Prüfungen: bekannte Originalbytes beider Richtungen, Export, Portfehler,
  USB-Unterbrechung, explizite begrenzte Wiederverbindung, Kapazitätsfehler,
  Livehistorienbegrenzung, Einstellungen ohne Autostart, HTTP-Authentifizierung
  und CSRF sowie validierte WPA2-/MAC-/Adresskonfiguration.
- Windows: die 11 neuen Tests ebenfalls erfolgreich. Ein zusätzlicher Lauf der
  bisherigen Protokolltests ist dort bei der Unix-Socket-Prüfung mangels AF_UNIX
  gescheitert; dieselbe Prüfung besteht im vollständigen Linux-Lauf.
- React-Produktionsbuild erfolgreich. Die Menüpunkte Sniffer und Service-AP
  wurden im Browser an einer lokalen Testinstanz geprüft, einschließlich des
  Zustands ohne angeschlossene USB-Geräte. Keine Produktionskonfiguration verändert.
- Physischer Pi-1-/ARMv6-Durchsatz, diDatatracker-Eingangsstufe und RT3070-AP
  sind damit noch nicht hardwareseitig abgenommen. Die Teststellung steht aus.

Das Paket wird ausschließlich über `tools/build_headless.py` erstellt und durch
Herkunfts-, Identitäts- und Artefaktprüfungen kontrolliert. Diese Erweiterung
wurde noch nicht auf den laufenden Pi installiert.
