# ChangeLog

Die Baugruppen haben eigene Revisionsnummern. Dieses Protokoll beschreibt den gemeinsamen Veröffentlichungsstand; Details des Simulators stehen in [simulator_rp2040/CHANGELOG.md](simulator_rp2040/CHANGELOG.md).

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
