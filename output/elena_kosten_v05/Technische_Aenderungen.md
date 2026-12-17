# ELENA OPT-05 – technische Änderungen und Prüfgrenzen

Copyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.

## Gemeinsamer Platinenaufbau

Zentrale, COP-E, COP-XE und LTE verwenden vier Kupferlagen. Signalvias haben 0,30 mm mechanische Bohrung und 0,45 mm Kupferdurchmesser; größere Leistungs- und Massevias sind zulässig. Alle Vias gehen durch die gesamte Platine und sind beidseitig mit Lötstopp überdeckt. Laser-, Blind- und Buried-Vias sind nicht vorgesehen. Bohrungen in offenen SMD-Lötpastenflächen werden geometrisch geprüft und vermieden. Damit wird kein gefüllter/überkupferter Via-in-Pad-Prozess bestellt.

Die nominelle Ringbreite kleiner Signalvias beträgt 0,075 mm. Die Fertigung verwendet die dokumentierte Standardkombination 0,30/0,45 mm und normale beidseitige Via-Abdeckung. Bohrungen über 0,40 mm werden durch kleinere bzw. parallele Leistungsdurchkontaktierungen ersetzt. Individuelle Prozessabstimmungen und Sonderfreigaben sind keine Designvoraussetzung. Der Auftrag nutzt Standard-FR-4, vier Lagen, grünen Lötstopp, ENIG und eine normale SMT-Schablone. Die mechanischen Montage- und Akustikbohrungen bleiben erhalten. Die nativen dielektrischen Schichtwerte dienen als Entwurfsreferenz; es wird kein kundenspezifischer Laminataufbau vorgeschrieben.

Das LTE-Board ist vollständig auf einer Seite bestückt. Die Zentrale und beide COP-Varianten bleiben beidseitig bestückt. Eine weitere Vergrößerung zur Erzwingung einseitiger Bestückung würde die mechanischen Vorgaben und kurze Versorgungsanschlüsse beeinträchtigen. Alle elektrischen Bestückungspositionen der Fertigungs-BOM sind SMT; mechanische Lautsprechermontage und Feldverdrahtung sind gesonderte Arbeitsschritte.

## Zentrale und 55-V-Versorgung

Der bisherige isolierte lokale 5-V-Wandler wird durch einen LM76005RNPR mit SRP1265A-6R8M ersetzt. Die lokale Versorgung ist für 5 V / 4 A aus der bestätigten 24-V-SELV-USV mit 18–30 V Eingang vorgesehen. Sie versorgt Zentrale und optionales LTE-Board. Die vorhandene unabhängige Überspannungsüberwachung bleibt erhalten. Der neue lokale Wandler ist nicht galvanisch getrennt; die Massebrücke ist im Stromlaufplan ausdrücklich dargestellt.

Die SPE-Speisung erfolgt über einen externen Mean Well DDR-120B-48, auf 55,0 V eingestellt, an einem eigenen abgesicherten USV-Abzweig. Er gehört zur Kalkulation, sitzt jedoch separat auf der Hutschiene. Er darf nicht aus dem abgesicherten 3,15-A-AUX-Abgang der Zentrale gespeist werden. J2 erhält das separate 55-V-Leitungspaar. Für die Vollausstattung sind USV-Leistung, Einschaltstrom, Leitungsquerschnitt, Sicherungskoordination und Umgebungstemperatur gemeinsam auszulegen. Ein 7,5-A-Abzweig ist ein Auslegungsansatz, keine geprüfte Sicherungsselektivität.

Beide unabhängigen Punkt-zu-Punkt-SPE-Ports behalten Klasse 14 und maximal 0,6 A Kabelstrom. Je COP sind bis zu 20 W PD-Leistung vorgesehen. Das sekundäre Lastbudget von 13,8 W einschließlich Audio, 3-W-Notbeleuchtung, Piktogrammen und AUX bleibt erhalten. Bei angenommenen 83 % Wirkungsgrad plus Mindestlast liegt die rechnerische Aufnahme unter 20 W. Der Nachweis bei Grenzleitung, gleichzeitigem Audiobetrieb und Einschaltvorgängen steht am Prototyp aus.

Die PSE-High-Side-Gates liegen über der Portspannung: bis zu 58 V + 10,6 V im normalen Betriebsbereich. Gate- und Ladungspumpennetze erhalten deshalb dieselben erhöhten Abstandsregeln wie der PSE-Leistungskreis. Die herstellerbedingten engen Pinabstände bleiben auf die jeweiligen Bauteilbereiche begrenzt. ADIN2111-AH/AL-Netze sind analoge Versorgungen hinter Ferriten, keine MDI-Differenzpaare.

Die I/O-Erweiterung erhält ihr eigenes 24-V-Netzteil. Das Host-Interface liefert keine Energie für die I/O-Lasten. Die bestehenden 5-V-/Signalanschlüsse zum LTE-Board bleiben elektrisch erhalten.

## COP-E und COP-XE

Beide Varianten behalten die vollständige zentrale SPE-Versorgung sowie den isolierten LT3748-Wandler. Audio- und Notbeleuchtungsfunktionen bleiben vollständig erhalten. Die Leiterplattenabmessungen bleiben innerhalb 65 × 130 mm; die Bauhöhe ist mit Gehäuse, Lautsprecher und Einbauumgebung mechanisch zu prüfen.

COP-E erhält das aufgelötete analoge MEMS-Mikrofon Same Sky CMM-2718AB-38108-TR. Sein Landpattern erlaubt 0,30-mm-Durchkontaktierungen außerhalb der Lötpastenflächen. Das frühere Elektret-Mikrofon hätte an seinem eingeschlossenen Innenkontakt einen Sonderprozess benötigt. R701 ist ausdrücklich DNP; C714 entkoppelt die 1,8-V-Mikrofonversorgung. Die Pinbelegung lautet 1 OUT, 2 GND, 3 VDD, 4 GND. Die untere Schallöffnung und die NPTH-Öffnung dürfen nicht verschlossen werden. Der CPL-Aufnahmepunkt bezieht sich auf die Gehäusemitte, nicht auf den versetzten Akustikursprung. Verstärkung, Störabstand und Akustik sind am Muster abzugleichen.

Das MEMS-Mikrofon darf nach Herstelleranweisung nicht gewaschen oder ultraschallgereinigt werden. Für das Mikrofon werden das Hersteller-Reflowprofil und die normale trockene SMT-Verarbeitung ohne Wasch- oder Ultraschallprozess zugrunde gelegt. Der COP-E-Lautsprecher wird mechanisch montiert und verdrahtet; er ist keine automatische SMT-Position. COP-XE verwendet externe anschließbare Audioelemente. Die Preisübersicht gilt für die bestückten Platinen und weist diese mechanischen/externen Leistungen als nicht enthalten aus.

## LTE und Fertigungsfreigabe

Das LTE-Board verwendet das bestückbare Quectel EC200U-EU-Cat-1-Modul; kein NB-IoT-/LTE-M-Shield wird als Ersatz für VoLTE vorausgesetzt. VoLTE-Firmware, Betreiberfreigabe, SIM, Antenne, PCM/UART-Ansteuerung und Gesprächsverhalten müssen im Zielnetz qualifiziert werden. Die Bauteilorientierung ist aus nativen Pinbelegungen und Bestückungsdaten abgeleitet; die CPL-Rotation bleibt an die physische Pinbelegung gebunden. Die übliche Modellzuordnung erfolgt im normalen JLCPCB-Bestellablauf.

Native ERC/DRC, Schaltplanparität und geometrische Prozessprüfungen dokumentieren den CAD-Stand. Sie bescheinigen keine bestandene EMV-, Temperatur-, Impuls-, Isolations-, Notruf- oder Zulassungsprüfung. Ein verbindlicher Gesamtpreis benötigt die aktuelle vollständige Lieferantenkalkulation einschließlich Beschaffung/Beistellung, Übermengen, Rüstmitteln, CAM, Transport und gegebenenfalls Programmierung/Funktionsprüfung. Es wird nichts bestellt.

## Herstellergrundlagen

- [ADIN2111](https://www.analog.com/media/en/technical-documentation/data-sheets/adin2111.pdf)
- [LTC4296-1](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4296-1.pdf)
- [LM76005](https://www.ti.com/lit/ds/symlink/lm76005.pdf)
- [DDR-120](https://www.meanwell.com/Upload/PDF/DDR-120/DDR-120-SPEC.PDF)
- [CMM-2718AB-38108-TR](https://www.sameskydevices.com/product/resource/cmm-2718ab-38108-tr.pdf)
- [JLCPCB-Bestückungsgebühren](https://jlcpcb.com/help/article/pcb-assembly-price)

## Verbindlicher Standardprozess ohne individuelle Sonderfreigabe

Die ADIN2111-Wärmefläche besitzt durchgehendes Massekupfer mit vier normalen Lötstoppöffnungen und acht Pastenöffnungen. Die Pastendeckung beträgt rund 50,9 Prozent. Drei mechanische 0,30/0,60-mm-Vias liegen im 0,80 mm breiten, mit Lötstopp bedeckten Kreuz zwischen den Lötflächen. Die Bohrungen liegen außerhalb der offenen Lötflächen; eine Epoxyfüllung oder Überkupferung wird nicht verwendet. Diese Ausführung wird geometrisch im nativen CAD geprüft; die gelieferten Masken- und Pastendaten werden aus genau diesem geprüften Stand exportiert. Sie ist keine Anforderung an einen individuell vereinbarten Fertigungsprozess.

Für LTE werden bisherige 0,50-mm-Via-Bohrungen bei unverändertem Kupferland auf 0,40 mm reduziert. Bei 18 µm angenommener Mindestmetallisierung liegt der berechnete Barrel-Widerstand einer 1,6 mm langen 0,40-mm-Durchkontaktierung bei etwa 1,21 mΩ; bei 2 A sind das rund 2,42 mV und 4,84 mW. Große 0,80-mm-Leistungsbohrungen werden durch je zwei parallele 0,40-mm-Bohrungen ersetzt; die gesamte Barrel-Kupferquerschnittsfläche bleibt erhalten. Alle Varianten kommen damit ohne größere, schlechter überdeckbare Vias aus.


Veröffentlichte Prozessgrundlagen: [Via-Abdeckung](https://jlcpcb.com/help/article/pcb-via-covering), [0,30/0,45-mm-Via-Geometrie](https://jlcpcb.com/blog/how-to-avoid-pitfalls-in-pcb-design), [grüner Lötstopp und LDI](https://jlcpcb.com/blog/basic-design-of-solder-mask), [QFN-Pastenaufteilung](https://jlcpcb.com/blog/ultimate-guide-to-qfn-package). Die geometrische Prüfung verlangt mindestens 0,04 mm Abstand zwischen Bohrungsrand und offener Lötstoppfläche (Rechentoleranz 0,001 mm); Grundlage ist die veröffentlichte LDI-Registrierung von ±0,02 mm für vier Lagen. Die Bohrungen sind nicht Bestandteil einer offenen Lötfläche. Die Prüfung umfasst beide Platinenseiten.
