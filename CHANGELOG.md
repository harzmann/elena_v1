# ChangeLog

Die Baugruppen haben eigene Revisionsnummern. Dieses Protokoll beschreibt den gemeinsamen Veröffentlichungsstand; Details des Simulators stehen in [simulator_rp2040/CHANGELOG.md](simulator_rp2040/CHANGELOG.md).

## 2026-12-26 – Mini-Beta Pi107f Ethernet, Testarchiv und Firmwarepause

- Ausschliesslich den unveraenderten, getesteten Pi107f-Ethernet-Build als Mini-Beta freigegeben; fertiges Transfer-ZIP einschliesslich aller3BINs und exakter oeffentlicher Buildquellen erneut geprueft. SPI4MHz ist eine explizite erforderliche NVS-Einstellung.
- Alle anderen Firmwareversionen als archivierte, nicht freigegebene Teststaende gekennzeichnet und mit SHA256-Katalog archiviert; bisherige Herkunftsmerkmale, Quellen und Nachweise erhalten.
- Aktuellen Firmware-/Pi-Sprachstand und Pruefberichte als Quellen eingefroren. Keine neue Firmwarekompilierung, keine Geraete- oder Serverbereitstellung. Private Register, Originalkopien, Ereignisarchive und Betriebszugangsdaten ausgeschlossen.
- Weitere Firmwareentwicklung bis zur Verfuegbarkeit eines SPE-Versuchstraegers fuer Zentrale und Fahrkorb pausiert; Status im deutschen und englischen README dokumentiert.

## 2026-12-17 – Standard JLCPCB OPT-05 und Premium-Unterlagen

- Zentrale, COP-E, COP-XE und 4G/LTE als vollständig geroutete Vierlagen-Variante „Standard JLCPCB“ dokumentiert. Mechanische Signalvias 0,30/0,45 mm; Leistungsbohrungen bis 0,40 mm. Standard-FR-4, grüner Lötstopp, ENIG und beidseitige Via-Abdeckung; keine Via-Füllung, Kupferkappen oder HDI-Verfahren. Individuelle Prozessbestätigung ist keine Designvoraussetzung.
- Zentrale: LM76005 für lokale 5 V / 4 A aus der 18–30-V-USV, externer DDR-120B-48 auf 55 V mit eigenem abgesichertem USV-Zweig. Beide COP-Varianten vollständig über SPE-Klasse 14 gespeist; isolierte COP-Versorgung und Notlichtbudget bleiben erhalten. LTE einseitig bestückt.
- Native ERC/DRC einschließlich Warnungen, offener Verbindungen und Schaltplanparität bei allen vier Baugruppen jeweils 0. Hashgebundene Standardprozess-, Pasten-/Via- und BOM/CPL-Prüfungen beigefügt; keine Prüfausschlüsse ergänzt.
- Einheitliche A3-Querformat-Unterlagen: sechs Layout-/Bestückungsseiten je Baugruppe in 1:1 mit 50-mm-Kontrollmaß; je drei Schaltplanseiten für Zentrale/COP und eine für LTE. Native KiCad-Quellen mit lokalen Bibliotheken, Gerber/Bohrdaten, vollständige BOM/CPL und Mengenplanung für je 25 Bestückungen im [Standard-JLCPCB-Dossier](output/elena_kosten_v05/README.md).
- Netto-Planung für vier Lose zu je 25 bestückten Platinen einschließlich 25 externer 55-V-Wandler samt Absicherung: 11.618,27–15.119,11 €. Preisstände und ausdrücklich gekennzeichnete Budgetansätze sind dokumentiert; kein verbindliches JLCPCB-Gesamtangebot. Funktions- und Temperaturqualifikation am Prototyp stehen aus.
- Deutsche und englische README mit getrennten Standard-/Premium-Verweisen auf Stromlaufpläne, Layouts und Quellen. Premium erhält die bisherigen Sechslagen-Stände PROTO-04 (Zentrale/COP-XE) und SMT-04 (COP-E). Das ältere LTE-Board ist ausdrücklich als Vierlagen-Archiv gekennzeichnet; bestehende Mechanik-/3D-Ansichten bleiben ihrer jeweiligen Revision zugeordnet.
- Veröffentlichung der CAD-/Fertigungsunterlagen und zugehörigen Prüf-/Exportwerkzeuge; keine Bestellung oder Zahlung.

## 2026-12-17 – Headless-Simulatorquellen und gemeinsame Build-Unterstützung

- Quellen des Raspberry-Pi-Headless-Simulators 1.6.5 mit Python-Dienst, nativer C++-Anbindung, React-Oberfläche, Protokolladaptern, Tests und Anleitungen ergänzt.
- Zugehörige gemeinsame Pico-Quellen und Build-/Artefaktprüfwerkzeuge übernommen. Quellkopien bytegleich zum Arbeitsstand geprüft; Python-Dateien auf Syntax geprüft. 13 Zeitstempel-/Protokolltests unter Linux bestanden.
- Veröffentlichung als Quellenstand. Keine neuen Firmware-, Windows- oder Web-Auslieferungsartefakte und kein Deployment.

## 2026-12-17 – PROTO-03: Ferritzuordnung, Lageralternativen und neue JLCPCB-Entwürfe

- FB700/FB701: falsche Littelfuse-Sicherungs-MPN durch Murata BLM21PG221SN1D / C85840 ersetzt. Der native 0805-Ferrit-Footprint war korrekt; frühere Footprintdiagnose berichtigt.
- 34 Referenzen / 17 neue MPN-Gruppen: passende Widerstands-/X7R-/Tasteralternativen, LT3748-H-Temperaturklasse für die Zentrale und Panasonic-SVP-Elkos. LTE-C6-Lötflächen, Höhenangaben und Modelle abgeglichen; alle Pin-/Netzzuordnungen erhalten.
- Native ERC/DRC einschließlich Warnungen, offener Verbindungen und Schema-Parität jeweils 0. BOM/CPL bijektiv, keine THT-Bauteilanschlüsse. Aktualisierte A3-Layouts 1:1, drei Schaltplanseiten für Zentrale/COP-XE; LTE vollständig auf einer A3-Seite, leere zweite Seite entfernt. Gerber/Bohrdaten/Prüfsummen und [Fertigungssatz](output/elena_prototyp_v03/README.md) aktualisiert.
- Neue [JLCPCB-Angebotsentwürfe](output/jlcpcb_proto03_angebotspruefung_20261217/README.md) mit abschließend geprüften ENIG-/Dicken-/POFV-Einstellungen. USB-C-Menge 0 korrigiert, Molex/Omron exakt zugeordnet. Je fünf PCBs, zwei bestückt: Zentrale 623,02 €, COP-XE 439,39 €, LTE 248,06 €, vor Versand/Steuern. Zentrale/COP-XE weiterhin Teilangebote mit zusammen 28 offenen Beschaffungsgruppen; keine vollständige Fertigungsfreigabe.
- Modellplatzhalter, manuelle SMD-Montage/Vorrichtung und CAM-Annahme dokumentiert. Keine Bestellung, Zahlung, Reservierung, Supportnachricht, Veröffentlichung oder Deployment. Firmware/PC-Software/Webzentrale unverändert.

## 2026-12-17 – PROTO-02: Zentrale, COP-XE und LTE für je zwei Bestückungen

- Prototypen-BOM bereinigt: aktive SMD-Klemmen, Samtec-TSM-LTE-Verbindung, verifizierter 100-V-Kondensator, korrigierte TDK-MPN, vollständige 953-Ω-/1-W-Teilenummer, ESD-Dioden, Präzisionsersatz für 40 Ω, 30-mΩ-Shunt und CL12-pF-/25-MHz-Quarz. Kleinmengenquellen für beibehaltene Magnetik, Halter und weitere Teile dokumentiert.
- Hersteller-Landpatterns, zusätzliche Klemmenkontakte und Anschlussleitungen angepasst. COP-XE mit Molex-PicoBlade-Mikrofonanschluss und JST-PH-Lautsprecherbuchse; werksseitig konfektionierte Schallwandler separat beschaffbar. Keine Mikrofon-/LED-Trägerplatinen. Alternativer Lautsprecheranschluss und LED-Buchsen unbestückt. MICBIAS=AVDD und 1-kΩ-Vorwiderstand dokumentiert; Firmware nicht geändert.
- Sichtbare Schaltplanbeschriftungen mit neuen Artikeln abgeglichen; Mikrofon und Lautsprecher als externe Geräte dargestellt. A3-Querformat: je drei Stromlaufplanseiten für Zentrale/COP-XE, zwei für LTE; Layouts 1:1 mit Kontrollmaß.
- ERC, DRC einschließlich Warnungen, offene Verbindungen und Schema-/Layout-Parität jeweils null; keine neuen Prüfausnahmen oder abgeschwächten Isolationsabstände. Prozessprüfung ohne THT-Bauteilanschlüsse; mechanische Durchgangsvias mit dokumentiertem POFV-Verfahren bleiben erhalten.
- [Fertigungssatz](output/elena_prototyp_v02/README.md) und [native Quellen](hardware/elena_prototyp_v02/README.md) lokal bereitgestellt. Je fünf PCBs, zwei bestückt. Lieferanten-CAM, konkrete Artikel-/Modellzuordnung und Musterqualifikation noch erforderlich. Keine Bestellung, Lieferantenanfrage, Veröffentlichung oder Deployment.

## 2026-12-16 – SMT-04: vollständiger SMD-Umbau der vier Hauptbaugruppen

- Zentrale, COP-E, COP-XE und LTE vollständig geroutet; zusätzliche SMD-Mikrofon- und LED-Träger für COP-XE. Native ERC/DRC einschließlich Warnungen, offener Verbindungen und Schaltplanabweichungen jeweils null. Keine DRC-Einzelausschlüsse zur Freigabe ergänzt.
- THT-Bauteilanschlüsse durch SMD-Ausführungen ersetzt: Push-in-Klemmen, USB-C/RJ45, Steckleisten, Mikrofon und LEDs. Mechanische NPTH-Führungszapfen/Befestigungen bleiben erhalten. Lautsprecher, Leitungen, Shunts und Isolierteile benötigen Endmontage.
- Isolierte SMD-Flyback-Versorgung der Zentrale für 18–30 V / 5 V / 6 A; COP-SMD-Versorgung mit SPE-Klasse 14 und gemeinsamem 20-W-PD-Eingangsbudget. Ausgangsspannungsabgleich, Last-, Temperatur- und Systemqualifikation am Muster bleiben erforderlich.
- Mechanisch gebohrte Durchkontaktierungen, keine Laser-/Blind-/vergrabenen Vias. Kleine Bohrungen in Pastenflächen werden verfüllt und kupferüberdeckt; zwei alte offene 0,8-mm-Bohrungen der Zentrale durch parallele kleine Via-Anordnungen bei erhaltenen Kupferlands ersetzt. Prozessprüfung: keine THT-Anschlüsse und keine großen offenen Bohrungen unter Paste.
- Stromlaufpläne mit tatsächlich neu angeordneten Symbolen/Verdrahtung: drei lesbare A3-Querformatseiten je Zentrale/COP, zwei für LTE, eine für jeden Träger. Layouts 1:1, ohne Detailvergrößerungen und mit 50-mm-Kontrollmaß.
- BOM, DNP, CPL, Pad-/Pin-1-/Bohrungslisten, native Lagenaufbaudaten, Gerber und Beschaffung für je 25 Bestückungen mit Quell-/Dateiprüfsummen zusammengestellt. Lieferanten-CAM und die genaue Bestückungsmodell-Ausrichtung sind noch zu bestätigen; keine bestätigten neuen JLC-Gesamtkosten.
- COP-Ansichten verwenden gemeinsame native Koordinaten für Montage und Explosion; Rückansichten gespiegelt. Zentrale mit erhöhten isolierenden Haltern und angepassten CombiNorm-Control-Ausschnitten dokumentiert. Offline-3D-Syntax geprüft; interaktive Browserprüfung in dieser Umgebung gesperrt.
- [SMT-04-Unterlagen](hardware/elena_smt_v04/README.md), [Prüfübersicht](output/elena_smt_v04/SMT4_Release/Pruefuebersicht.md). Arbeitsstand lokal aktualisiert; keine Bestellung, Lieferantenanfrage, Veröffentlichung oder Deployment. Vor Serienfreigabe dokumentierte Musterqualifikation erforderlich.

## 2026-12-16 – SER-02: A3-Kompaktfassung und JLCPCB-Angebotsprüfung

- Layout-PDFs ohne Detailausschnitte, alle Lagen in 1:1 mit 50-mm-Kontrollmaß auf A3 quer.
- Stromlauf-PDFs auf drei Seiten je Zentrale/COP und zwei für LTE zusammengefasst; kleine Druckschrift ausdrücklich dokumentiert. Elektrische CAD-Quellen und Fertigungsgeometrie unverändert.
- Vier JLCPCB-Entwürfe mit je 25 Bestückungen angelegt, Gerber/BOM/CPL hochgeladen und MPN-Suche verbessert. Teilpreise und originale Zuordnungsdownloads archiviert; vollständiger Endpreis wegen Fehlteilen und offener CAM-/Modellprüfung nicht bestätigt. Keine Bestellung.

## 2026-12-16 – SER-02: Kostenoptimierung der Serienhardware

- Zentrale auf diskreten W5500 mit magnetischem RJ45 umgestellt; SPE Klasse 14 erhalten.
- COP-E und COP-XE auf gemeinsame konventionelle Leiterplatte mit Hi-Link-20-W-Wandler umgestellt. LTE auf Quectel EC200U-EU Cat 1 mit UART/PCM geändert.
- Alle vier Platinen vollständig geroutet: native ERC/DRC einschließlich Parität und offenen Verbindungen ohne Meldungen. Ausschließlich mechanische Durchgangsvias, keine HDI-Vias.
- A3-Unterlagen, BOM/CPL, Gerber/Bohrdaten, Prüfberichte und Kostenplanung für je 25 Stück unter [SER-02](hardware/elena_serie_v02/README.md). Preise sind Planwerte; Prototyp- und Fertigungsfreigabe offen. Keine Bestellung oder Veröffentlichung.

## 2026-12-16 – Versuchsträger V0.11.10: Rufaufbau und Sprechaktivität

- RTP-Puffer synchronisiert sich nach Sendepausen neu; P100-Quittierung wird wieder erkannt. Frische Sprechstellen-Heartbeats werden bei der Medienfreigabe mit einem nach dem Empfang erfassten Zeitstempel bewertet.
- Medienverarbeitung holt kurze Verzögerungen begrenzt nach; FIR-Akkumulation verwendet die native Einfachpräzision. Kurze Sprach-WebSocket-Frames werden gemeinsam mit ihrem Header geschrieben, TCP-Verzögerungen sind für die Sprachverbindung ausgeschaltet.
- Sprechstellen erhalten nach neuer WELCOME-Sitzung eine Anmeldefrist für die erste Steuerungsmeldung. Offene und abgeschlossene Anforderungen werden unterschieden; ein abgeschlossener Ruf löst nach Zentralen-Neustart keinen erneuten Ruf aus.
- Fahrkorb und Maschinenraum: großes Lautsprecher-Piktogramm mit „NOTRUFZENTRALE SPRICHT“, ausschließlich aus empfangenem Leitstellen-Audio vor der lokalen Mischung, mit 400 ms Nachlauf. Zwei grafische Varianten aus tatsächlichem Zeichencode geprüft; Testansage und Anzeige am Fahrkorb vom Anwender bestätigt.
- ELENA-Protokollserver hält den PCMA-Medienstrom auch während stiller Abschnitte aktiv. Backend-/Webdateien vor und nach dem Deploy geprüft. Windows-Konfiguration enthält die passenden V0.11.10-Firmwaredateien; der Quellstart verwendet den aktuellen Firmwareordner bzw. `ELENA_FIRMWARE_OUT`.
- Beide angeschlossenen Geräte aktualisiert und je drei Flashbereiche bytegleich zurückgelesen; öffentliche Konfiguration unverändert. P100-Rufe, Vollduplex-Freigabe, Testansage und Wiederanmeldung geprüft. Maschinenraum mangels Hardware nicht physisch geprüft; RGB-Optikfreigabe bleibt separat. [Anleitung und Belege](docs/SOFTWARE_V11_10.md).

## 2026-12-16 – JLC-01-Fertigungsunterlagen und SPE-Klasse 14

- Zentrale und Standard-Sprechstelle hardwareseitig auf Klasse14 umgestellt: Strommesswiderstände, PSE-Sicherung, CMC/Diplexer und PD-Klassencodierung angepasst; größere Drosseln neu platziert und Verbindungen geroutet.
- A2-Eingang als separater abgesicherter24V-Zweig dokumentiert und im Stromlaufplan getrennt; J1.4 wird nicht als60W-PSE-Zuleitung verwendet. Angepasste HDI-Dielektrika für die100µm-Laserbohrungen der Zentrale.
- 357 elektrische PCB-Positionen mit konkreten Herstellerartikeln aufgelöst. JLC-BOM/CPL, vier1-fach-Bestückungsnutzen mit Fiducials, Gerber-/Bohrdaten und A3-Bestückungszeichnungen erstellt.
- Je PCB-Typ fünf Platinen und zwei Bestückungen geplant. Standard-Sprechstelle umfasst getrennte Haupt- und Mikrofonplatine. Drei Baugruppenpakete mit Quell-, Prüf- und Dateiprüfsummenbezug vorbereitet.
- Native Einzelplatinen-ERC/DRC und Nutzen-DRC ohne Fehler, Warnungen oder offene Verbindungen. Keine CAD-Regelausnahmen ergänzt. Keine Bestellung, Lagerreservierung oder bereits erteilte Herstellerfreigabe.
- [Fertigungspakete](output/jlcpcb_fertigung_v01/README.md), [neuer Hardwarestand](hardware/elena_jlc_v01/README.md). Betriebssoftware und Gerätequalifikation für diese Serienhardware bleiben eigene Inbetriebnahmearbeiten.

## 2026-12-15 – Versuchsträger und USB-Konfiguration V0.11.9

- PC-IP beim Internetprofil und bei Sprechstellen deaktiviert; vorhandene Adresse bleibt erhalten und wird bei inaktivem Feld nicht übertragen.
- Verbundschlüssel zeigt den vom Gerät gemeldeten Speicherstatus. Eine neue Feldeingabe wird erst nach Speichern und erneutem Lesen als gespeichert bestätigt; geheime Schlüssel bleiben verborgen.
- Zentrale: große SIP-/RTP-Puffer und temporäre Empfangsstrukturen vom Task-Stack in feste Speicherbereiche verlegt. Stackreserve per USB und Neustartgrund im SD-Diagnoseprotokoll ergänzt.
- RGB-Ausgabe: zwei Treiber-Bildspeicher mit Freigabe über Treiberereignis, ohne Vollbildkopie. Jedes Bild zeichnet den gesamten Hintergrund einschließlich der Navigationsleiste neu.
- Zentralen-SDK tatsächlich mit 64-Byte-Daten-Cachezeilen gebaut und bei abweichender Einstellung durch eine Kompilierprüfung gesperrt. Siebenminütiger Gerätetest mit laufendem Simulator, Telemetrie, Fahrkorbverbindung und SD-Export bestanden; optische Rückmeldung zur abschließenden Fassung noch ausstehend.
- 122 Hosttests ohne Fehler, ein Test übersprungen; 10.004 Prüfungen der Bildspeicherübergabe und 42 Grafikprüfungen über alle Zentralenseiten. [Laufzeit- und Gerätebelege](output/software_v11_9_usb/Pruefungen/).
- [Bedienung und Updateablauf](docs/SOFTWARE_V11_9.md). Sprechstellen bleiben beim kompatiblen Versionsstand V0.11.7; Maschinenraum-Hardware war nicht verfügbar.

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
