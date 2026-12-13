# ELENA COP-V01 – Platinenfertigung und Bestückung

© 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0; kommerzielle Nutzung nur mit vorheriger ausdrücklicher schriftlicher Zustimmung. Rechte an Drittbibliotheken bleiben bestehen.

Die beiden Hauptplatinen sind elektrisch gleich. Die Varianten E/XE unterscheiden sich durch den Front- und Kabelsatz. Die nativen KiCad-Dateien sind maßgebend. Gerber/Excellon sind Fertigungsvorbereitung eines noch nicht am Muster qualifizierten Entwicklungsentwurfs.

## Leiterplatte

- 65 × 130 mm; vier NPTHØ4,5 mm im Raster57 ×122 mm. Kein leitender Kontakt zu den vorhandenen M4-Bolzen vorgesehen.
- Gesamtstärke1,200 mm einschließlich je10µm Lötstoppmaske. Sechs Kupferlagen, symmetrischer HDI-Aufbau1+4+1, ENIG.
- F.Cu35µm / Dielektrikum75µm / In1.Cu18µm /200µm / In2.Cu18µm /488µm Kern / In3.Cu18µm /200µm / In4.Cu18µm /75µm / B.Cu35µm.
- Mindestleiter0,15 mm, Standardregelabstand0,20 mm; örtliche Vorgaben in der KiCad-Regeldatei. Kupfer zur Platinenkante mindestens0,50 mm.
- Primär–Sekundär und zu isolierten Feldeingängen3 mm. Zwischen beiden unabhängigen Feldeingängen2 mm. SPE-Leiter und CHASSIS am J1 gemäß eigenen2-mm-Regeln. Dies ist ein SELV-Entwurf, kein Nachweis einer sicherheitsgerichteten Isolationskategorie.

## Bohr- und Via-Prozesse

`engineering/VIP_HDI_Bohrplan.csv` nennt jeden tatsächlichen PCB-Via und jeden kleinen PTH-Kontakt der Footprints mit Koordinate, Durchmesser, Netz und Lagenpaar. `PCB_Metriken.json` enthält die Inventur und den SHA256-Bezug zur COP-E-Platine.

1. Durchgehende PCB-Vias und Footprint-VIP-/ThermalbohrungenØ0,20 bzw.0,30 mm harzfüllen, planar schleifen und überkupfern: IPC4761TypVII. Außenseiten bündig; keine offenen Löcher unter Bauteilanschlüssen. Dies gilt auch für gegenüberliegende Bauteilkörper über diesen PCB-Vias.
2. Laser-MicroviasØ0,10 mm mit0,25-mm-Land auf B.Cu–In4.Cu kupferfüllen und überkupfern. Die äußere dielektrische Dicke beträgt75µm. Restring nominal75µm; Fertigungstoleranzen bestätigen lassen.
3. Vergrabene KernviasØ0,20 mm / Land0,50 mm zwischenIn1.Cu undIn4.Cu entsprechend den getrennten Bohrdateien fertigen und verfüllen.
4. Größere echte Anschlussbohrungen der Phoenix-Stecker und des DC/DC-Wandlers werden normal durchkontaktiert und **nicht** verfüllt. Die vier Montagebohrungen bleiben nichtmetallisiert.
5. Vor Auftrag müssen Fertiger und Bestücker Lagenaufbau, Ätztoleranzen, Via-Füllung, Planarität, Masken-/Pastendaten und das Bohrdateipaket bestätigen. DurchgangsbohrungenØ0,20 mm durch1,20 mm entsprechen geometrisch6:1.

## Bestückung und Prüfung

- Zweitseitige SMT-Bestückung; Positionen in den native KiCad-Projekten und den getrennten CSV-Positionslisten. Anschlussrichtung und Pin1 der gewinkelten Stecker beachten.
- U41 und Feldstecker besitzen echte Anschlussdrähte; diese entsprechend dem dokumentierten Freiraum kürzen und auf Berührung mit gegenüberliegenden Körpern prüfen. PCB-VIP-Flächen sind keine Anschlussdrähte.
- Der native KiCad-Positions-/Gerberexport verwendet sein kartesisches Koordinatensystem (hier negative Y-Werte nach unten am Blatt). Eigene mechanische Einbauzeichnungen verwenden den ausdrücklich angegebenen Ursprung links oben mit Y nach unten. Die Daten nicht ohne Beachtung dieses Bezugs spiegeln.
- TP1 sind drei unbestückte Messflächen (+5V/+3,3V/GND), kein Steckverbinder und kein zusätzlicher Versorgungseingang.
- Generische Passivwerte vor Beschaffung in konkrete freigegebene Bestelltypen umsetzen. DC-Bias, ESR, Ripple und Temperaturderating der Kondensatoren sowie Sättigungsstrom der Induktivitäten bestätigen.
- JP640 für normalen Betrieb auf RUN stecken. GPIO-Zuordnung, Reset-Pulldown des Codecs und Watchdog-Hauptablauf beachten. Die vorhandene Labor-WLAN-Firmware ist kein unverändert geeigneter COP-Treiber.
- Vor Systembetrieb zentrale ECO COP-PSE14 umsetzen. Notlicht vorläufig12V/max3W; Piktogramme und AUX nur innerhalb des gemeinsamen Leistungsbudgets anschließen.
- Nach Bestückung: strombegrenzte Erstinbetriebnahme, SCCP/MFVS, alle Versorgungsschienen und Kurzschlussfälle prüfen; danach Akustik, Firmware, Thermik, EMV, USV und den vollständigen Notrufablauf. Originalmusterpassung und Austauschfreigabe sind offen.

## Kabelsatz / JST-GH-Kontakte

GHR-02V-S mit SSHL-002T-P0.2 verwenden. Diese Kontakte sind für AWG30–26 (0,05–0,13mm²) und Isolationsdurchmesser0,76–1,0mm vorgesehen. Lautsprecher: zwei verdrillte AWG26-Adern (0,13mm²), Mikrofon: geschirmtes AWG28-Paar, LEDs: je zwei AWG28-Adern (0,08mm²). Länge XE je1m. Crimpwerkzeug, Zugentlastung und Auszugskraft qualifizieren. Bei1m Lautsprecherkabel beträgt der berechnete Kupfer-Schleifenwiderstand bei20°C etwa0,27Ohm; Lautstärke am Muster abstimmen. [JST-GH-Datenblatt](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf).
