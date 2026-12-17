# ChangeLog

Die Baugruppen haben eigene Revisionsnummern. Dieses Protokoll beschreibt den gemeinsamen Veröffentlichungsstand; Details des Simulators stehen in [simulator_rp2040/CHANGELOG.md](simulator_rp2040/CHANGELOG.md).

## 2026-12-17 – Headless-Simulatorquellen und gemeinsame Build-Unterstützung

- Quellen des Raspberry-Pi-Headless-Simulators 1.6.5 mit Python-Dienst, nativer C++-Anbindung, React-Oberfläche, Protokolladaptern, Tests und Anleitungen ergänzt.
- Zugehörige gemeinsame Pico-Quellen und Build-/Artefaktprüfwerkzeuge übernommen. Quellkopien bytegleich zum Arbeitsstand geprüft; Python-Dateien auf Syntax geprüft. 13 Zeitstempel-/Protokolltests unter Linux bestanden.
- Veröffentlichung als Quellenstand. Keine neuen Firmware-, Windows- oder Web-Auslieferungsartefakte und kein Deployment.

## 2026-12-15 – Gemeinsamer Veröffentlichungs- und Auslieferungsstand

- Webzentrale: Browser-Icon aus dem gelieferten Iconpaket V3 übernommen; ICO mit 16/32/64 Pixeln, neues Webimage und bytegleiche öffentliche Datei geprüft.
- Aktuelle Firmware-, Windows-, Pico- und Webzentralenquellen einschließlich Build-/Prüfwerkzeugen und versionierten Anleitungen zusammengeführt.
- Fertige Firmware für alle drei Rollen, vollständiges Windows-Paket und Webbundle erneut gegen den aktuellen Quellstand und vollständige Prüfsummen geprüft.
- Aktuelles [Windows-/Firmwarepaket](output/ELENA_Aktuell_20261215.zip) ergänzt. Ältere Unterlagen bleiben als technische Historie erhalten.
- Veröffentlichungskopie unterstützt wiederholte Übernahme und vorhandene versteckte Windows-Dateien.

## 2026-12-14 – Versuchsträger V0.11.8 / Sprechstellen V0.11.7

- Zentrale: asynchrones SNTP mit stündlichem Abgleich und geprüftem Schreiben der PCF85063-RTC; UTC intern, Ortszeit auf dem Display. USB-Zeitvorgabe aktualisiert auch die Systemzeit.
- Simulatorstart und neue Telemetrieerfassung bei fehlender Zeit gesperrt. Vorhandene undatierte Datensätze werden nicht versendet oder nachdatiert. ELENA-Seite zeigt den Grund; Zeit-, Simulator- und Übertragungszustände werden auf SD protokolliert.
- USB: begonnene Zentralen-Antworten bleiben bei kurzzeitig negativem HWCDC-Verbindungsstatus erhalten. SD-Export und Statusabfragen im abschließenden Lauf ohne Lesewiederholung geprüft.
- Sprechstellen: vollständiger PSRAM-Zeichenpuffer vor AMOLED-Übertragung, WLAN-Piktogramm mit Empfangsanzeige und WLAN-Start unabhängig vom Verbundschlüssel. Fahrkorb aktualisiert und ruhiges Bild bestätigt; Maschinenraum gebaut, Hardware nicht verfügbar.
- Zentrale aufgespielt und geprüft: zusätzlicher Langlauf von gut acht Minuten, insgesamt über zwölf Minuten durchgängige Laufzeit ohne beobachteten Neustart. Simulator und Telemetrie aktiv; ruhige Anzeige nach mehr als fünf Minuten wiederaufgenommenem Versand bestätigt. Alter Testpuffer nach ausdrücklicher Benutzerfreigabe zurückgesetzt.
- 62 neue native Prüfungen bestanden; 102 bestehende Hosttests ohne Fehler, ein Test übersprungen. Anleitung: [SOFTWARE_V11_8.md](docs/SOFTWARE_V11_8.md). Windows-EXE V0.11.5 unverändert; aktualisierte Firmware im [Versionsbeschreibung](docs/SOFTWARE_V11_8.md).

## 2026-12-14 – Versuchsträger V0.11.6: Statussymbole

- Gemeinsame Kopfzeile mit WLAN-, Telemetrie- und Notrufsymbolen auf allen Zentralenseiten. Aktive Übertragung und frische Datensatzquittierung getrennt; Service-/Prüfrufe und Rückrufe werden gesondert dargestellt.
- Simulatorzustand rechtsbündig neben Datum/Uhrzeit auf der Statusseite. Pause, Rufhalt und erforderliches Fortsetzen ausdrücklich erkennbar.
- 30 Prüfungen des C++-Zustandscodes und 30 gerenderte Beispielansichten abgeschlossen. Zentrale geflasht; Laufzeit, Bildaktualisierung und Telemetrie ohne beobachteten Neustart geprüft. Einzelne USB-Leseabfragen mussten wiederholt werden; Berichte dokumentieren dies.
- Windows-EXE V0.11.5 und Sprechstellen-Firmware V0.11.4 unverändert; neue Zentralen-Firmware V0.11.6 im Paket enthalten. Anleitung: [SOFTWARE_V11_6.md](docs/SOFTWARE_V11_6.md).

## 2026-12-14 – Versuchsträger V0.11.5: Speicherleiste und RGB-Anzeige

- Gemeinsame Schaltfläche „Speichern + Neustart“ oben rechts in der USB-Leiste, oberhalb der Einstellungs-Tabs. Drei tabinterne Schaltflächen entfernt; Speicherablauf der tatsächlich gebauten EXE unverändert geprüft.
- Zentralen-SDK mit PSRAM-XIP und sicherem RGB-Interruptpfad neu gebaut; TLS-Speicher in PSRAM verlegt. Flackern bei aktivem Simulator und Telemetrie am Versuchsträger als behoben bestätigt.
- HTTPS-Telemetrie auf Kern 1 verlagert und kooperative Pause ergänzt. Watchdog bleibt aktiv; Tasknamen bei Task-Watchdog-Timeout werden ohne Flash-Zugriff im RTC-RAM festgehalten.
- Windows- und Zentralen-Version V0.11.5; Sprechstellen-Firmware V0.11.4 unverändert. Anleitung: [SOFTWARE_V11_5.md](docs/SOFTWARE_V11_5.md).
- Prüfung: fünf UI-/Flash-Regressionstests, sechs Layoutkombinationen, natives ELENA-App-Icon und gut zwei Minuten Gerätebetrieb ohne Neustart. Acht Telemetriedatensätze mit HTTP 200 bestätigt; Gerätekonfiguration erhalten.

## 2026-12-14 – Versuchsträger V0.11.4: WLAN-Diagnose

- WLAN-Start von der Vollständigkeit des Sprechstellen-Verbundschlüssels getrennt. SSID und WLAN-Kennwort reichen zur WLAN-Anmeldung; authentifizierte Sprechstellen bleiben gesondert gesperrt.
- Zentrale: Diagnose → WLAN Diagnose mit asynchronem SSID-Scan, AP-Anmeldung, IP/Gateway/DNS, Kanal, Empfang und verständlichen Fehlerhinweisen. Rufe haben Vorrang.
- USB-Befehl `wifi_diagnose`, zusätzliche Windows-Schaltfläche und [Bedienung](docs/SOFTWARE_V11_4.md) ergänzt. Keine Ausgabe von Kennwörtern oder Schlüsseln.
- Bisherigen DIO-Bootfix, internen DMA-Bildpuffer, IP-Vorschläge und natives ELENA-App-Icon erhalten. Drei Firmwarevarianten gebaut; Hosttests und Zentralen-USB-Prüfung liegen im Lieferpaket.

## 2026-12-14 – Projektübersicht und Veröffentlichung

- Deutsches README nach Projektbeschreibung, Zentrale, COP-E/COP-XE/Standard-Sprechstellen, 4G/LTE, 8/8 DI/DO, Pico-Simulator, Webzentrale, Waveshare-Versuchsträger und Lizenz gegliedert.
- Gleich gegliederte englische Fassung `README.en.md` mit gegenseitiger Sprachverlinkung ergänzt.
- Je Hardwarebaugruppe direkte Links zu interaktiver 3D-Ansicht, Stromlaufplan, Board-Layout, Produktbildern, Quellen und Prüfstand aufgenommen.
- Pilot `https://elena.fleeton.info/` sowie Quellen und öffentliche Betriebs-/Schnittstellenhinweise der Webzentrale in den Repository-Stand aufgenommen. Private Laufzeitdaten, Schlüssel, Zugangsdaten und standortspezifische Migrationsprotokolle werden nicht veröffentlicht.
- Pico-2-W-Quellen V1.5 und vollständiges Lieferpaket mit WLAN-/HTTPS-Anbindung, Windows-Konfiguration und ELENA-Branding aufgenommen.
- Aktuelle Firmware-Erweiterungen für das optionale Standard-SIP-Profil und eingehende Standortanrufe aufgenommen; veröffentlichte ältere Binärpakete bleiben eigene Buildstände.
- Veröffentlichungsmanifest aktualisiert; [Link-, Test- und Pilotprüfung](docs/VEROEFFENTLICHUNG_V04.json) dokumentiert. GitHub Pages wird aus dem Commit veröffentlicht; der laufende Pilot wird gegen den aktuellen Stand geprüft.
- Keine Änderung der nichtkommerziellen Nutzungsbedingungen; Copyright Jörg Harzmann und Drittanbieterrechte bleiben erhalten.

## 2026-12-13 – COP-PCB V02 und Pilotintegration

- Getrennte COP-E-/COP-XE-KiCad-Platinen V02 vollständig geroutet; native ERC/DRC jeweils ohne Fehler, Warnungen, offene Verbindungen und Schaltplanabweichungen abgeschlossen.
- COP-E mit direkt bestücktem Mikrofon und LEDs, PCB-Lautsprecherkorb, festen Lötleitungen und drei zusätzlichen M2-Montagebohrungen umgesetzt. COP-XE behält abgesetzte Akustik und LEDs.
- USB-C an die linke rückseitige Platinenkante verlegt; flacheren 100-µF-Kondensator vorgesehen. Gemeinsames Einbau-/Explosionsmodell nominal 65 × 130 × 23,6 mm, Zielgrenze 65 × 130 × 24 mm; reale Musterprüfung offen.
- A3-Stromlauf-, Layout- und Montageunterlagen, Fertigungsdaten, Padzuordnung und interaktive Ansichten aktualisiert. Referenz: Commit `b13510a`.
- Webzentrale-Pilot bereitgestellt; Pico-Direktanbindung und ELENA-Logo ergänzt. Standort-, Audio- und Langzeitabnahme sowie externe Sicherung bleiben separat offen.

## 2026-12-12/13 – Labor, Standard-Sprechstelle und Zentralenrouting

- Waveshare-Labor V09 mit dokumentierter Halbduplex-, AEC-/Vollduplex- und Konferenzlogik sowie Hostprüfungen erstellt.
- Standard-Sprechstelle S-V01 im BOPLA BoTouch einschließlich Haupt-/Mikrofonplatine und Gehäuseunterlagen erstellt.
- Zentrale und I/O auf Routingrevision V03 abgeschlossen, bei erhaltenen V02-Dateinamen; native Prüfberichte und Fertigungsanforderungen ergänzt.
- Pico V1.4 mit SD-/USB-Massenspeicher-Übergabe, RTC-Synchronisierung und Pico-2-W-/LCD-Unterstützung dokumentiert.

© 2026 Jörg Harzmann. Es gelten [LICENSE](LICENSE) und die jeweiligen Drittanbieterhinweise.

## 0.11.0 – 14. Dezember 2026

- Ausgehender, TLS-geprüfter ELENA-Sprachkanal über Port 443 mit individuellen Gerätetokens, privaten getrennten Asterisk-Sprachplätzen und Rückruf über dieselbe Verbindung.
- Optionales registrierendes SIP-Konto mit Digest, UDP/TCP/TLS, Proxy-/Rufzielkonfiguration, PCMA/RTP und optionalem STUN; SRTP im ESP32-TK-Profil bleibt nicht implementiert.
- Importierbarer Gerätezugang, maskierte SIP-Geheimnisse, Diagnose und Übernahme vorhandener V0.10-Konfigurationen.
- Servicerufnummern mit separater Service-Rufart, Operatorreihenfolge, Anrufer-/Zielnummernanzeige und Klingelhinweis; keine automatische Anlagenidentifikation anhand Caller-ID.
- Asterisk-StasisEnd bereinigt beendete Gespräche und gibt Sprachkapazität frei.


## Webportal V0.12 – 14.12.2026

- Vollständige SIP-Anschlussverwaltung für erreichbare Inhouse- und Cloud-TK-Anlagen mit geschützter Passwortspeicherung, optionalen TLS-Clientdaten, Aktivierung und echtem Asterisk-Registrierungsstatus.
- Änderungen werden atomar nach Asterisk übernommen, bei laufenden Gesprächen verschoben und bei Fehlern auf den bisherigen Dateistand zurückgesetzt. Passwortwechsel erneuern die Authentifizierungsobjekte.
- Servicerufnummern wählen verwaltete Anschlüsse aus; Kontokennungen können auf eine feste Servicerufnummer abgebildet werden. IP-Anschlüsse ohne REGISTER bleiben als solche erkennbar.
- Backend-, Browser- und Asterisk-Integrationstests einschließlich Registrierung über UDP/TCP/TLS, Ablehnung, Korrektur, eingehendem Gespräch, Deaktivierung und Neustart.


## Portalhinweise V0.12.1 – 14.12.2026

- Dokumentation, Betriebsartauswahl und SIP-Formularhinweise auf Cloud-Hosting mit Cloud-TK sowie lokales Hosting mit TK im selben Netzwerk ausgerichtet.
- Lokale Serverbereitstellung mit Asterisk und passenden SIP-/Audio-LAN-Adressen ausdrücklich beschrieben; zugehörige Registrar- und Quellnetz-Hinweise angepasst.
- Web-Build, vorhandene Browserprüfungen und mobile Ansicht geprüft; neue Portaltexte auf der Webzentrale bereitgestellt.
