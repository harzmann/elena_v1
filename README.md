# ELENA – Elevator Network Assistent

[English](README.en.md) · [ChangeLog](CHANGELOG.md) · [3D-Ansichten](https://harzmann.github.io/elena_v1/) · [Webzentrale-Pilot](https://elena.fleeton.info/)

Offline-HTML-Dateien herunterladen und lokal im Browser öffnen; die 3D-Ressourcen sind eingebettet.

## Platinenvarianten: Standard JLCPCB und Premium

**Standard JLCPCB** bezeichnet den aktuellen OPT-05-Stand mit vier Kupferlagen für Zentrale, COP-E, COP-XE und 4G/LTE. Mechanische Vias ab 0,30 mm Bohrung, beidseitige Lötstoppabdeckung und normale SMT-Bestückung; eine individuelle Prozessbestätigung ist keine Designvoraussetzung. Beide COP-Varianten werden zentral über SPE versorgt; der externe 55-V-Wandler ist separat dokumentiert und kalkuliert.

[Alle aktuellen A3-Unterlagen und Fertigungsdaten](output/elena_kosten_v05/README.md) · [Gesamtpaket ZIP](output/elena_kosten_v05/ELENA_OPT05_Gesamtpaket.zip) · [Standard-Fertigungsparameter](output/elena_kosten_v05/Standardfertigung.md) · [Kalkulation für je 25 Bestückungen](output/elena_kosten_v05/Kalkulation/README.md) · [Native KiCad-Quellen](hardware/elena_kosten_v05/KiCad/).

**Premium** bezeichnet die bisherigen Sechslagen-Entwürfe: PROTO-04 für Zentrale und COP-XE, SMT-04 für COP-E. I/O und BoTouch behalten ihre bisherigen eigenen Revisionen. Ihre eigenen Revisions-, Versorgungs- und Fertigungsvorgaben bleiben maßgeblich; die Varianten sind keine austauschbaren Fertigungssätze. Die verlinkten Gehäusebilder und 3D-Ansichten zeigen die jeweils angegebene frühere Revision und bilden den OPT-05-Bestückungsstand nicht automatisch ab.

| Baugruppe | Standard JLCPCB – vier Lagen | Premium – bisherige sechs Lagen |
|---|---|---|
| Zentrale | [A3-Unterlagen und Fertigungsdaten](output/elena_kosten_v05/Zentrale/) | [PROTO-04: Quellen und Prüfstand](output/elena_prototyp_v04/Zentrale/Fertigungsdaten/Export_Audit.json) |
| COP-E | [A3-Unterlagen und Fertigungsdaten](output/elena_kosten_v05/COP-E/) | [SMT-04: KiCad](hardware/elena_smt_v04/KiCad/E/) |
| COP-XE | [A3-Unterlagen und Fertigungsdaten](output/elena_kosten_v05/COP-XE/) | [PROTO-04: Quellen und Prüfstand](output/elena_prototyp_v04/COP-XE/Fertigungsdaten/Export_Audit.json) |
| 4G/LTE | [A3-Unterlagen und Fertigungsdaten](output/elena_kosten_v05/4G-LTE/) | Keine Sechslagen-Version; [älterer Vierlagen-Entwurf](hardware/elena_prototyp_v04/KiCad/M/) |
| Standard-Sprechstelle – BoTouch | Noch keine OPT-05-Variante | [Sechslagen-Hauptplatine und Zweilagen-Mikrofonplatine](hardware/elena_sprechstelle_v01/README.md) |
| 8/8 DI/DO | Noch keine OPT-05-Variante | [Sechslagen-Entwurf](hardware/elena_v02/KiCad/I/) |

„Standard-Sprechstelle“ bezeichnet die BoTouch-Bauform; „Standard JLCPCB“ bezeichnet die Fertigungsvariante. Native ERC/DRC einschließlich offener Verbindungen und Schaltplanparität sind für alle vier OPT-05-Baugruppen jeweils null. CAD-Prüfungen ersetzen die Funktions- und Musterqualifikation nicht. Frühere Prototypen- und Serienstände bleiben nachfolgend als Archiv erreichbar.

## Internet-Telefonie V0.11

Die Zentrale kann sich mit individuellem ELENA-Gerätezugang direkt über HTTPS-Port 443 mit der Webzentrale verbinden. Am Standortrouter sind dafür keine VPN-Einstellungen oder Portfreigaben nötig. Alternativ steht ein registrierendes SIP-Konto für Telefonanlagen zur Verfügung (IPv4/PCMA, UDP/TCP/TLS; RTP, kein ESP32-SRTP). Die unterstützten Profile und Grenzen beschreibt [SOFTWARE V0.11](docs/SOFTWARE_V11.md).

Das [V0.11-Paket](output/software_v11/README.txt) enthält Firmware für alle drei Rollen und das Windows-Konfigurationsprogramm. [Einrichtung, Servicerufnummern und Operatorzuordnung](webzentrale/docs/INTERNET_TELEFONIE_V11.md).

## Projektbeschreibung

ELENA ist ein Entwicklungsprojekt für Aufzug-Notruf, Sprachkommunikation, Vernetzung und Anlagenanalyse. Es verbindet eine Zentrale, Sprechstellen, optionale I/O- und Mobilfunkmodule, einen Pico-Fahrstuhlsimulator und eine webbasierte Leitstelle.

Dieses Repository enthält KiCad-Schaltungen und Platinenlayouts, A3-Unterlagen, Gehäuse- und Montageentwürfe, interaktive 3D-Ansichten sowie Firmware, Laborsoftware und Webzentrale. Die einzelnen Baugruppen haben eigene Revisionsstände. Serienentwurf, Waveshare-Versuchsträger und Simulator sind getrennte Entwicklungsstände; ein bestandener CAD- oder Softwaretest ist keine Freigabe für den sicherheitsbezogenen Aufzugbetrieb. Reale Muster-, Akustik-, EMV- und Systemabnahmen stehen entsprechend den jeweiligen Prüfberichten aus.

## ELENA Zentrale

ESP32-basierte Zentrale für RJ45-Ethernet und den vorgesehenen SIP-Rufweg zur Notrufzentrale. Die Sprechstellen werden im Serienkonzept über 10BASE-T1L-SPE einschließlich zentraler Speisung angebunden. USB-C und RJ45 sitzen unten links neben den Schraubklemmen. Das Gehäuse ist für BOPLA CombiNorm Control vorgesehen; I/O und LTE sind getrennte Hutschienenmodule.

| Unterlage | Link |
|---|---|
| Interaktive 3D-Ansicht und Explosion | [Zentrale im Browser](https://harzmann.github.io/elena_v1/?model=Z) · [Offline-Ansicht](output/elena_v02/ELENA_Explosionszeichnung_Interaktiv.html?model=Z) |
| Stromlaufplan | [Standard JLCPCB – 4 Lagen, A3](output/elena_kosten_v05/Zentrale/ELENA_Zentrale_Stromlaufplan_A3_OPT05.pdf) · [Premium – 6 Lagen, A3](output/elena_prototyp_v04/Zentrale/ELENA_Zentrale_Stromlaufplan_A3_PROTO04.pdf) |
| Board-Layout | [Standard JLCPCB – 4 Lagen, A3](output/elena_kosten_v05/Zentrale/ELENA_Zentrale_Layout_A3_OPT05.pdf) · [Premium – 6 Lagen, A3](output/elena_prototyp_v04/Zentrale/ELENA_Zentrale_Layout_A3_PROTO04.pdf) |
| Produktansichten | [Produktbild](output/elena_v02/Bilder/Zentrale_Produktbild.png) · [Anschlussdetail](output/elena_v02/Bilder/Zentrale_Anschluesse_Detail.png) · [Ansichten als A3-PDF](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Quellen und Prüfstand | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/Z/) · [Premium – KiCad PROTO-04](hardware/elena_prototyp_v04/KiCad/Z/) · [Premium – Prüfstand](output/elena_prototyp_v04/Zentrale/Fertigungsdaten/Export_Audit.json) |

**Premium:** vollständig gerouteter Sechslagen-Stand PROTO-04 mit SPE-Klasse 14. [Eigene Fertigungsdaten und Prüfberichte](output/elena_prototyp_v04/Zentrale/Fertigungsdaten/Export_Audit.json) dokumentieren diese Revision. Die Produkt- und Gehäuseansichten oben stammen weiterhin aus V02/V03.

## ELENA Sprechstellen

### COP-E

Einbauziel ist der Ersatz einer 2N 919640E zusammen mit der ELENA-Zentrale. Mikrofon und gelbe/grüne LEDs sind direkt auf der PCB bestückt; bei Nutzung der LEDs werden Lichtleiter benötigt. Der VISATON K50FL wird in einem zweiteiligen PCB-Korb befestigt und über kurze feste Lötleitungen angeschlossen. Notruftaster und Notbeleuchtung sind abgesetzt bei den Etagen-/Türtastern vorgesehen.

| Unterlage | Link |
|---|---|
| Interaktive 3D-Ansicht und Explosion | [COP-E](https://harzmann.github.io/elena_v1/cop/e/) · [Einbauansicht](https://harzmann.github.io/elena_v1/cop/e/?mode=installation) · [Offline-Datei](output/elena_cop_v02/ELENA_COP_E_Interaktiv.html) |
| Stromlaufplan | [Standard JLCPCB – 4 Lagen, A3](output/elena_kosten_v05/COP-E/ELENA_COP-E_Stromlaufplan_A3_OPT05.pdf) · [Premium – 6 Lagen, A3](output/elena_smt_v04/SMT4_PDF/ELENA_COP-E_Stromlaufplan_A3_SMT04.pdf) |
| Board-Layout | [Standard JLCPCB – 4 Lagen, A3](output/elena_kosten_v05/COP-E/ELENA_COP-E_Layout_A3_OPT05.pdf) · [Premium – 6 Lagen, A3](output/elena_smt_v04/SMT4_PDF/ELENA_COP-E_Layout_A3_SMT04.pdf) |
| Produktansichten | [Produktbild](output/elena_cop_v02/Bilder/E/Produktbild.png) · [Mechanik, Ansichten und druckbare Explosion – A3](output/elena_cop_v02/PDF/ELENA_COP_E_Mechanik_A3_V02.pdf) |
| Quellen und Prüfstand | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/E/) · [Premium – KiCad SMT-04](hardware/elena_smt_v04/KiCad/E/) · [Premium – Prüfstand](output/elena_smt_v04/SMT4_Release/Pruefuebersicht.json) · [V02-Mechanik und Grenzen](hardware/elena_cop_v02/README.md) |

### COP-XE

Einbauziel ist der Ersatz einer 2N 919640XE. Die bisherige Premium-Sechslagen-Platine verwendet dieselbe SPE-Anbindung und zentrale Versorgung wie COP-E; Lautsprecher, Mikrofon und LEDs sind abgesetzt angeschlossen. Die gezeigten externen Akustikpositionen sind Einbaubeispiele.

| Unterlage | Link |
|---|---|
| Interaktive 3D-Ansicht und Explosion | [COP-XE](https://harzmann.github.io/elena_v1/cop/xe/) · [Einbauansicht](https://harzmann.github.io/elena_v1/cop/xe/?mode=installation) · [Offline-Datei](output/elena_cop_v02/ELENA_COP_XE_Interaktiv.html) |
| Stromlaufplan | [Standard JLCPCB – 4 Lagen, A3](output/elena_kosten_v05/COP-XE/ELENA_COP-XE_Stromlaufplan_A3_OPT05.pdf) · [Premium – 6 Lagen, A3](output/elena_prototyp_v04/COP-XE/ELENA_COP-XE_Stromlaufplan_A3_PROTO04.pdf) |
| Board-Layout | [Standard JLCPCB – 4 Lagen, A3](output/elena_kosten_v05/COP-XE/ELENA_COP-XE_Layout_A3_OPT05.pdf) · [Premium – 6 Lagen, A3](output/elena_prototyp_v04/COP-XE/ELENA_COP-XE_Layout_A3_PROTO04.pdf) |
| Produktansichten | [Produktbild](output/elena_cop_v02/Bilder/XE/Produktbild.png) · [Mechanik, Ansichten und druckbare Explosion – A3](output/elena_cop_v02/PDF/ELENA_COP_XE_Mechanik_A3_V02.pdf) |
| Quellen und Prüfstand | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/XE/) · [Premium – KiCad PROTO-04](hardware/elena_prototyp_v04/KiCad/XE/) · [Premium – Prüfstand](output/elena_prototyp_v04/COP-XE/Fertigungsdaten/Export_Audit.json) · [V02-Mechanik und Grenzen](hardware/elena_cop_v02/README.md) |

Die Premium-Stände sind COP-E SMT-04 und COP-XE PROTO-04; ihre eigenen Prüfberichte sind maßgeblich. Die gezeigte V02-Mechanik hat einen CAD-Modulbauraum von nominal **65 × 130 × 23,6 mm**, bei einer Zielgrenze von 65 × 130 × 24 mm. Gegenstecker, Kabelradien, frontseitige Lichtleiter und externe XE-Akustik brauchen zusätzlichen Einbauraum. Eine bestätigte 1:1-Austauschfreigabe setzt den Originalmustervergleich voraus. [V01-Archiv](hardware/elena_cop_v01/).

### Standard – BOPLA BoTouch

Sprechstelle im BOPLA-Gehäuse 78010505.S2 mit physischem Notruftaster und kleinem OLED-Statusdisplay. Haupt- und Mikrofonplatine sind getrennt ausgeführt. Es ist kein zusätzliches 5-Zoll-Touchdisplay vorgesehen.

| Unterlage | Link |
|---|---|
| Interaktive 3D-Ansicht und Explosion | [Standard-Sprechstelle](https://harzmann.github.io/elena_v1/sprechstelle/) · [Offline-Datei](output/elena_sprechstelle_v01/ELENA_Sprechstelle_Interaktiv.html) |
| Stromlaufplan | [Premium – Standard-Sprechstelle – A3-PDF](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Stromlauf_A3_V01.pdf) |
| Board-Layouts | [Premium – Haupt- und Mikrofonplatine – A3-PDF](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Layout_A3_V01.pdf) |
| Produktansichten | [Produktbild](output/elena_sprechstelle_v01/Bilder/Produktbild.png) · [Produktansichten – A3](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Produktbilder_A3_V01.pdf) · [Mechanik](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Mechanik_A3_V01.pdf) · [Druckbare Explosion](output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Explosion_A3_V01.pdf) |
| Quellen und Prüfstand | [KiCad, Montage und Prüfberichte](hardware/elena_sprechstelle_v01/) |

S-V01: beide Platinen vollständig geroutet, ERC/DRC jeweils ohne Fehler, Warnungen, offene Verbindungen oder Schaltplanabweichungen. Physische Hardware- und Systemabnahme bleiben erforderlich.

## ELENA 4G/LTE Gateway

Die aktuelle Standard-JLCPCB-Erweiterung OPT-05 verwendet ein Quectel EC200U-EU (LTE Cat 1, vorgesehener VoLTE-Rufweg) und ist über UART/PCM angebunden. Die frühere Vierlagen-Revision PROTO-04 bleibt als Archiv verlinkt. Das Serienmodul ist ein separates Hutschienenmodul. Das zusätzliche ESP32-VoIP-/Mobilfunk-Gateway des Laboraufbaus ist als eigenes Integrationskonzept dokumentiert; sein Firmwarestand ist vom gerouteten LTE-Board zu unterscheiden.

| Unterlage | Link |
|---|---|
| Interaktive 3D-Ansicht und Explosion | [4G/LTE-Modul](https://harzmann.github.io/elena_v1/?model=M) |
| Stromlaufplan | [Standard JLCPCB – OPT-05, A3](output/elena_kosten_v05/4G-LTE/ELENA_4G-LTE_Stromlaufplan_A3_OPT05.pdf) · [Archiv – bisherige 4 Lagen, A3](output/elena_prototyp_v04/4G-LTE/ELENA_4G-LTE_Stromlaufplan_A3_PROTO04.pdf) |
| Board-Layout | [Standard JLCPCB – OPT-05, A3](output/elena_kosten_v05/4G-LTE/ELENA_4G-LTE_Layout_A3_OPT05.pdf) · [Archiv – bisherige 4 Lagen, A3](output/elena_prototyp_v04/4G-LTE/ELENA_4G-LTE_Layout_A3_PROTO04.pdf) |
| Produktansichten | [Produktbild](output/elena_v02/Bilder/LTE_Produktbild.png) · [Geöffnet](output/elena_v02/Bilder/LTE_Offen.png) · [Ansichten als A3-PDF](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Quellen und Konzept | [Standard JLCPCB – KiCad](hardware/elena_kosten_v05/KiCad/M/) · [Archiv – KiCad](hardware/elena_prototyp_v04/KiCad/M/) · [Archiv – Prüfstand](output/elena_prototyp_v04/4G-LTE/Fertigungsdaten/Export_Audit.json) · [Labor-Gateway-Konzept](docs/GATEWAY_KONZEPT_V01.md) |

Die native CAD-Prüfung ist ohne Fehler und offene Verbindungen dokumentiert. Ein realer VoLTE-/SIP-Sprachbetrieb wird dadurch noch nicht nachgewiesen.

## ELENA 8/8 DI/DO Erweiterung

Acht Eingänge für **5–30 V**, acht geschützte Plus schaltende Ausgänge und LED-Signalisierung je Kanal. Die Ausgangsspannung ist **für jeden Ausgang einzeln auf 5, 12 oder 24 V wählbar**. Separates Hutschienenmodul für CombiNorm Control.

| Unterlage | Link |
|---|---|
| Interaktive 3D-Ansicht und Explosion | [8/8 DI/DO](https://harzmann.github.io/elena_v1/?model=I) |
| Stromlaufplan | [Premium – I/O-Board – A3-PDF](output/elena_v02/PDF/ELENA_IO_Board_Stromlauf_A3_V02.pdf) |
| Board-Layout | [Premium – I/O-Board – A3-PDF](output/elena_v02/PDF/ELENA_IO_Board_Layout_A3_V02.pdf) |
| Produktansichten | [Produktbild](output/elena_v02/Bilder/IO_Produktbild.png) · [Geöffnet](output/elena_v02/Bilder/IO_Offen.png) · [Ansichten als A3-PDF](output/elena_v02/PDF/ELENA_Produktbilder_Ansichten_A3.pdf) |
| Quellen und Prüfstand | [KiCad](hardware/elena_v02/KiCad/I/) · [Routing V03 und Fertigungsvorgaben](hardware/elena_v02/STATUS.md) |

Vollständig gerouteter konventioneller Sechslagenentwurf; native ERC/DRC ohne Fehler, Warnungen, offene Verbindungen oder Schaltplanabweichungen. Belastbarkeit und Schaltverhalten sind am Muster zu qualifizieren.

## Pico Fahrstuhlsimulator

Autonomer Simulator für fünf Haltestellen, Fahrten, Türzustände, Rufe, Last und Fehlerprofile. Aktuelles WLAN-Ziel ist **Pico 2 W / RP2350 mit Waveshare Pico-LCD-1.3**, SD-Karte und DS3231-RTC. V1.5 ergänzt direkte HTTPS-Telemetrie zur ELENA-Webzentrale, Windows-Konfiguration auf dem USB-SD-Datenträger sowie ELENA-Startbild und Programm-Icon. Das Pico-H-/SH1107-Ziel bleibt als getrennte Variante ohne WLAN erhalten.

- [Quellen, Build und Bedienung](simulator_rp2040/README.md) · [Änderungen](simulator_rp2040/CHANGELOG.md)
- [Pico-2-W-Verdrahtung](simulator_rp2040/docs/PICO2W_LCD.md) · [WLAN-/ELENA-Einrichtung](simulator_rp2040/docs/ELENA_WLAN.md)
- [Vollständiges V1.5-Paket als ZIP](output/Aufzugssimulator_Pico2W_ELENA_V1_5_komplett.zip) – entpacken und `START_ELENA.html` öffnen.
- [Anbindung an den Pilot](webzentrale/docs/PICO_ANBINDUNG.md)

Das Paket enthält keine privaten Gerätezugänge; diese werden separat konfiguriert. Hosttests ersetzen keine reale Funk-, TLS-, SD-, RTC- oder LCD-Abnahme.

## ELENA Webzentrale

[**ELENA-Pilot öffnen**](https://elena.fleeton.info/) · [Quellen und Betrieb](webzentrale/README.md) · [Schnittstellen](webzentrale/docs/SCHNITTSTELLEN.md) · [Bereitstellungsstand](webzentrale/docs/DEPLOYMENT_STATUS.md)

Pilot für bis zu zehn Kunden und insgesamt 25 Geräte mit Anlagenverwaltung, P100-Notrufbearbeitung, Browsertelefonie, Rollen und Servicefreigaben, Telemetrie und Anlagenanalysen. React/TypeScript im Browser, FastAPI und PostgreSQL im Backend; Asterisk, MQTT und OIDC/MFA ergänzen die Dienste. Anmeldung erfordert ein vom Betreiber eingerichtetes Konto. Zugangsdaten sind nicht Bestandteil dieses Repositorys.

Der bereitgestellte Softwarestand ist ein Pilot. Standortanbindung, reale Audiowege/Headsets, längerer Last- und Ausfallbetrieb sowie externe Sicherung und Wiederherstellung sind entsprechend dem [Prüfstand](webzentrale/docs/PRUEFUNGEN.md) noch abzunehmen. Er ist nicht als alleinige produktive Notrufzentrale freigegeben.

## ELENA Versuchsträger mit Waveshare Development Hardware

Aktueller Versuchsträger: **Zentrale V0.11.8 / Sprechstellen V0.11.7**. [Lieferpaket](output/ELENA_Aktuell_20261215.zip) · [Uhrzeit, Zeitsperren, Sprechstellen und Diagnose](docs/SOFTWARE_V11_8.md). Internetabgleich der RTC, Simulatorstart und Telemetrie nur mit gültiger Zeit, ELENA-Hinweise sowie SD-Log-Export sind am Aufbau geprüft. Windows-Tool: kompatible V0.11.5 mit neuen Firmwaredateien. Maschinenraum nur gebaut, physische Prüfung offen.

Der Laboraufbau besteht aus einer **Waveshare ESP32-S3-Touch-LCD-4.3B-Zentrale** und zwei **ESP32-S3-Touch-AMOLED-1.32-Sprechstellen** für Fahrkorb und Maschinenraum. Die Laboranbindung erfolgt über WLAN; die SPE-Serienplatinen sind ein eigener Hardwarestand. Maschinenraum-Servicegespräch, Fahrkorb-Notruf, Halbduplex-PTT und AEC-abhängige Vollduplex-/Konferenzfunktionen sind im V09-Softwarestand dokumentiert.

| Unterlage | Link |
|---|---|
| Aufbau Zentrale, Fahrkorb und Maschinenraum | [Aufbauanleitung V09 – PDF](output/elena_v02/Unterlagen/aufbau_touch_v09/Aufbauanleitung_NotrufLabor_V09.pdf) |
| Installation und Funktionstest V0.10 | [Schritt-für-Schritt-Anleitung – PDF](output/inbetriebnahme_waveshare_v10/Installation_Waveshare_ELENA_V010.pdf) – Firmware flashen, USB/WLAN konfigurieren, ELENA-Portal einrichten und Funktionen prüfen |
| Prüfprotokoll V0.10 | [22 Prüfpositionen zum Ausfüllen – CSV](output/inbetriebnahme_waveshare_v10/Pruefprotokoll_V010.csv) |
| Software und Betriebsarten | [V09-Inbetriebnahme](docs/SOFTWARE_V09.md) · [Benutzerhandbuch – PDF](output/elena_v02/Unterlagen/software_handbuch_v09/Benutzerhandbuch_NotrufLabor_V09.pdf) |
| Verdrahtung und Konzept | [Verdrahtungspläne – A3-PDF](output/elena_v02/Unterlagen/esp32s3_versuchsaufbau_v01/Verdrahtungsplaene_ESP32S3_A3.pdf) · [Kundenkonzept V09](output/elena_v02/Unterlagen/kundenkonzept_touch_v09/Kundenkonzept_NotrufLabor_V09.pdf) |
| Quellen und Tests | [Firmware](firmware/) · [PC-Laborsoftware](pc/) · [Tests](tests/) · [Prüfumfang V09](docs/TESTUMFANG_V09.md) |

Die neuere Firmware ergänzt ein optionales Standard-SIP-Profil für die Standortanbindung; Konfiguration und Grenzen sind in den [Schnittstellenhinweisen](webzentrale/docs/SCHNITTSTELLEN.md) beschrieben. Die veröffentlichten V09-Binärpakete sind anhand ihres jeweiligen Buildstands zu beurteilen. Reale Leitstellenkompatibilität und akustische Abnahme bleiben erforderlich.

### Aktueller Auslieferungsstand – 15.12.2026

[Geprüftes Windows-/Firmwarepaket](output/ELENA_Aktuell_20261215.zip) · [Zentrale V0.11.8 / Sprechstellen V0.11.7](docs/SOFTWARE_V11_8.md) · [Windows-Bedienung V0.11.5](docs/SOFTWARE_V11_5.md) · [SIP-Anschlüsse](webzentrale/docs/SIP_ANSCHLUESSE.md).

Das Paket enthält die aktuellen fertigen Firmwaredateien für alle drei Rollen und die vollständige Windows-Anwendung. Binärkennungen, vollständige Dateiprüfsummen und Zuordnung zum aktuellen Quellstand sind geprüft. Firmware- und Windows-Quellen, Buildwerkzeuge, Pico-Netzwerkerweiterungen und die versionierten Anleitungen stehen in diesem Repository. Frühere Dokumente beschreiben ihren jeweiligen historischen Entwicklungsstand.

### Aktualisierung V0.10 – Netzwerk, Simulator und ELENA

Stand 14.12.2026: [Startübersicht](output/START_SOFTWARE_V10.html) · [Benutzerhandbuch V0.10](output/software_handbuch_v10/Benutzerhandbuch_ELENA_V010.pdf) · [Technische Referenz](docs/SOFTWARE_V10.md) · [Historische technische Referenz V0.10](docs/SOFTWARE_V10.md).

Die [Schritt-für-Schritt-Installation für Waveshare und ELENA](output/inbetriebnahme_waveshare_v10/Installation_Waveshare_ELENA_V010.pdf) führt auf zwölf Seiten durch Flashen/BOOT-Modus, WLAN- und Stationskonfiguration, Geräteanlage und Zugangsexport im Portal sowie lokale, HTTPS- und SIP/P100-Funktionstests. Das [Prüfprotokoll mit 22 offenen Prüfpositionen](output/inbetriebnahme_waveshare_v10/Pruefprotokoll_V010.csv) wird am tatsächlichen Aufbau ausgefüllt; HTTPS-Telemetrie und Notruftelefonie werden getrennt geprüft.

Die drei Touch-Boards unterstützen wahlweise DHCP oder feste IPv4-Adressen. Vorgaben: Zentrale `192.168.77.1`, Fahrkorb `.11`, Maschinenraum `.12`, Netzmaske `/24`. Gültige bestehende V0.9-/V0.8-Konfigurationen werden übernommen; DHCP bleibt zunächst aktiv.

Der vorhandene Pico-Fahrstuhlsimulationskern läuft als Modellfunktion direkt auf der Zentrale. Die Touch-Seite zeigt Schacht, Fahrkorb, Tür und Last. Ein echter Fahrkorb-Notruf friert den Modellzustand ein, ohne den Notruf-/Audiobetrieb anzuhalten. Nach Rufende muss die Simulation bewusst fortgesetzt werden. Modellbefehle wirken nie auf reale Ausgänge. Die Sprechstellen behalten ihre bisherige UI ohne Logo.

Die Zentrale überträgt optional über verifiziertes HTTPS an die vorhandene ELENA-Webzentrale, mit individuellem Gerätezugang und einem dauerhaften Sendepuffer. P100/Audio bleibt ein gesonderter SIP-Weg. Das Windows-USB-Tool trägt dasselbe ELENA-Logo und EXE-/Fenstersymbol wie die Pico-Konfiguration. Paket vollständig entpacken und `software_v10/ELENA-Konfiguration/ELENA-Konfiguration.exe` starten; `_internal` beibehalten.

88 Hosttests, zwei Tests gegen eine isolierte ELENA-API-Datenbank sowie Prüfungen des gemeinsamen Puffer-/Quittungskerns gehören zur Verifikation. Hardwaretests, reale ESP32-TLS-/Flash-Ausfälle und Akustikabnahme stehen aus. WLAN bleibt die aktive Schnittstelle; Ethernet/SPE ist separate Hardware-/Treiberentwicklung. Die jeweiligen Build- und Testberichte liegen im V0.10-Paket.

## Lizenzhinweis

**Copyright © 2026 Jörg Harzmann. Jegliche kommerzielle Nutzung der eigenen ELENA-Materialien ist ohne vorherige ausdrückliche schriftliche Zustimmung von Jörg Harzmann untersagt.** Das betrifft insbesondere gewerbliche Fertigung, Verkauf, Vertrieb, Dienstleistungen und Integration in kommerzielle Systeme.

Es gelten die [Nutzungsbedingungen](LICENSE) und der [Copyright-Hinweis](COPYRIGHT.md). Das Projekt wird unter projektspezifischen nichtkommerziellen Bedingungen veröffentlicht, nicht unter einer OSI-Open-Source-Lizenz. Drittbestandteile behalten ihre eigenen Rechte und Lizenzen: [Drittanbieterhinweise](THIRD_PARTY_NOTICES.md), [Webzentrale](webzentrale/THIRD_PARTY.md) und [Pico](simulator_rp2040/licenses/README.txt).

Lizenz- und Zustimmungsanfragen: [GitHub-Profil harzmann](https://github.com/harzmann).

Die Webzentrale unterstützt die vollständige [SIP-Anschlussverwaltung im Portal](webzentrale/docs/SIP_ANSCHLUESSE.md): Zugangsdaten, Aktivierung und Asterisk-Registrierungsstatus für Cloud-Hosting mit Cloud-TK und lokales Hosting mit einer TK-Anlage im selben Netzwerk. In beiden Fällen meldet sich ELENA als SIP-Client an der TK an.
