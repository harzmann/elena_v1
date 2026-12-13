# ELENA COP-E und COP-XE – Entwicklungsstand COP-V01

© 2026 Jörg Harzmann. **Kommerzielle Nutzung ist nur nach vorheriger ausdrücklicher schriftlicher Zustimmung zulässig.** Es gilt die Projektlizenz LicenseRef-ELENA-NC-1.0; Rechte an Drittbibliotheken bleiben bestehen.

Die beiden zusätzlichen Sprechstellen verwenden eine gemeinsame Hauptplatine. COP-E ist für den Einbau anstelle einer 2N Lift1 919640E vorgesehen, COP-XE anstelle einer 919640XE. Die analoge Telefonleitung wird durch 10BASE-T1L mit IEEE-802.3cg-SPoE ersetzt. Sprache, Steuerdaten und Versorgung laufen über dasselbe Aderpaar. Ein optionaler Schirm-/Chassisanschluss ist kein dritter Betriebsleiter. Die vorhandenen analogen Telefonanschlüsse dürfen nicht an die neue SPE-Schnittstelle angeschlossen werden.

Die öffentlichen Herstellermaße bilden die Konstruktionsgrundlage. **Eine bestätigte 1:1-Austauschfreigabe liegt nicht vor:** Originalmuster, OEM-Toleranzen und die nicht veröffentlichten Einzellagen der Steckverbinder konnten nicht vermessen werden. ELENA benötigt die bezeichneten Gegenstecker und einen neu aufgelegten Kabelsatz. Die eigenen Zeichnungen und Modelle enthalten keine kopierten 2N-CAD-Daten, Firmware oder Sprachansagen.

## Interaktive Einbauansicht

Die vorhandenen Offline-Viewer enthalten jetzt die Schaltfläche **Einbau** mit fünf Montageschritten, Tableau-Transparenz, Teilansicht, Maßen und LED-Lichtleitern. [Bedienung, Maßgrundlage und aktueller Umsetzungsstand](EINBAU_INTERAKTIV.md). Explosion und Einbau zeigen denselben Aufbau V02 mit PCB-Audio; der Modulbauraum ist geometrisch auf 65 × 130 × 24 mm geprüft. Notruftaster und Notbeleuchtung sind abgesetzt bei Etagen- und Türtastern dargestellt. Die nativen CAD-Dateien und bisherigen PDFs dokumentieren weiterhin V01.

## Varianten und Mechanik

| Merkmal | COP-E | COP-XE |
|---|---|---|
| Einbauziel | 919640E | 919640XE |
| Elektronikmodul | 65 × 130 × 24 mm | 65 × 130 × 24 mm |
| Befestigung | 4 × M4, Raster 57 × 122 mm | identisch |
| Lautsprecher | VISATON K50FL, Ø50 × 8,1 mm, integriert | gleicher Lautsprecher, externer Halter und 1-m-Kabel |
| Mikrofon | CMA-4544PF-W, integriert und abgedichtet | gleiche Kapsel auf 25 × 25-mm-Halter, geschirmtes 1-m-Kabel |
| Anzeigen | gelbe/grüne 5-mm-LED, integriert | zwei LEDs mit je 1-m-Kabel |
| Bedienelement | vorhandener COP-Notruftaster | vorhandener COP-Notruftaster |

Koordinaten: links oben, Blick von der Kabine auf das COP; z nach hinten. M4-Zentren (4/4), (61/4), (4/126), (61/126) mm. Lautsprecherzentrum (32,5/27,5), Mikrofonzentrum (32,5/123), LEDs (22,5/113) und (42,5/113) mm. Die Lautsprecherperforation des bestehenden COP soll innerhalb Ø45 mm liegen. Mikrofon-/Lautsprecherabstand 95,5 mm; auch bei XE mindestens 90 mm vorsehen. Mikrofon und Lautsprecher jeweils akustisch zum COP abdichten, damit kein Schallkurzschluss entsteht.

Der Frontträger besteht aus 1,6-mm-FR4. Vier isolierende 12-mm-Distanzhülsen setzen die Vorderseite der 1,2-mm-Platine auf z=13,6 mm. Der rückseitige Berührungsschutz endet bei z=24 mm. Runde M4-Distanzmuttern OD7 × 6 mm dienen als Aufnahmen separater Clipbuchsen für die Abdeckung. Stehbolzenlänge, Eingriff und Clipkraft sind vor Übernahme am vorhandenen COP zu prüfen. STL-Dateien sind Prototyp-/Formreferenzen; Träger bevorzugt aus FR4 fräsen, Deckel aus PC herstellen. Die GH-Kabelkontakte werden mit AWG26 für den Lautsprecher und AWG28 für Mikrofon/LEDs bestückt; Isolationsdurchmesser0,76–1,0mm und Crimpbereich beachten. Der eigene externe Lautsprecherhalter besitzt 52 × 52 mm Lochraster und ist kein vermessener Nachbau des originalen XE-Halters.

Der K50FL wird auf einer geschlossenzelligen Dichtung OD50/ID46 ×0,5mm durch einen eigenen Haltering gehalten. Drei M1,6×6-Senkschrauben greifen ausschließlich durch den ELENA-Träger, nicht durch das Kunden-COP. Der Ring liegt bei z1,6–4,5mm und übergreift den Lautsprecherrand oberhalb z3,3mm. Zusätzliche TrägerbohrungenØ1,8 liegen bei (4,5/27,5), (60,5/27,5), (32,5/55,5)mm. Die Senkungen für KöpfeØ2,8 müssen bündig zur Front ausgeführt werden. Membranfreigang, Klemmkraft und Schraubenlänge am realen Lautsprecher prüfen. Der XE-Lautsprecher sitzt auf dem eigenen60×60-mm-Halter; dessen Außeneckenraster52×52mm wird separat befestigt.

Die Mikrofon-Schallöffnung im Träger und XE-Halter hatØ3mm. Eine DichtungOD9,5/ID3 ×0,5mm koppelt die rückseitige9,7-mm-Kapsel an; ein HalteringOD12/ID9,9 ×4mm und elektroniktauglicher elastischer Klebstoff sichern sie. Klebstoffverträglichkeit, Aushärtung und Vibrationsfestigkeit prüfen; Schallöffnung und Kapselöffnung freihalten. Die elf eigenen STL-Teile wurden auf geschlossene Dreiecksnetze geprüft. Passungen sind Prototypvorgaben.

Das einfarbige transparente ELENA-Logo sitzt bei beiden Varianten auf dem Rückdeckel in derselben 9,385 × 12-mm-Druckbox, 5 mm von links und 2 mm von oben. Rechts steht COP-E bzw. COP-XE. Auf der Front würde diese Position mit der Lautsprecheröffnung kollidieren.

## Versorgung einschließlich Notbeleuchtung

Die Zentrale speist nominell 55 V über einen Class-14-PSE-Port ein. LTC9111, die Class-14-Magnetik SRF0905A-471Y / MSD1048H-683MED und der isolierte THN30-4812WI stellen 12 V auf der Sprechstelle bereit. Zwei Schaltregler erzeugen 5 V und 3,3 V; ein eigener LDO versorgt den Codec-Kern mit 1,8 V. CLASSV liegt an STBY, CLASSC bleibt entsprechend Class14 unbeschaltet. Die Remote-Freigabe belastet STBY während der Klassifizierung nicht: Q46 ist ein MOSFET mit praktisch stromlosem Gate, R507 wird aus dem geschalteten PD_OUT gespeist; DZ508 schützt dessen Steuerknoten. Eine kontinuierliche Mindestlast aus drei 953-Ω-/1%-/1-W-Widerständen erhält die MFVS auch ohne CPU und angeschlossene Beleuchtung. Verlustleistung hierfür maximal rund 1,19 W, verteilt auf drei Bauteile.

Notlicht: **vorläufig 12 V DC / maximal 3 W** bis zur Festlegung der konkreten Leuchte. TPS1H200 schaltet den Ausgang hardwareseitig ein, begrenzt den Strom und versucht nach einem Fehler selbständig erneut einzuschalten. Netzwerkverlust und MCU-Neustart schalten das Notlicht nicht ab, solange die Versorgung besteht. Der Ausgang ist kein universeller Leuchtentreiber für Konstantstrom-LEDs. Eine vorhandene 24-V- oder stärkere Leuchte erfordert eine angepasste Auslegung.

| Verbraucher | Planungsbudget sekundär |
|---|---:|
| Notbeleuchtung | 3,0 W |
| Piktogramme gelb/grün | je 2,4 W, 12 V / 200 mA |
| Optionaler externer Hörschleifenverstärker | 3,0 W, 12 V / 250 mA |
| Logik, Sprache und Relais | 3,0 W |
| Summe | 13,8 W |

Mit angenommenen 83 % Wirkungsgrad des isolierten Wandlers, Mindestlast und PD-Steuerung sind es rund 17,9 W am PD. Class14 erlaubt 20 W. Der 30-W-DC/DC-Modulnennwert erweitert das zulässige SPE-Leistungsbudget nicht. Alle Zahlen sind Auslegungswerte, keine Messwerte. Leitungsgrenze vorläufig 25 Ω Schleifenwiderstand einschließlich Kontakte bei Betriebstemperatur. Bei 55 V / 18 W / 25 Ω ergeben sich ungefähr 45 V am PD und 0,40 A Leitungsstrom. Das ist keine pauschale Reichweitenfreigabe: Datenübertragung, Schleppkabel, Übergänge, Lastsprünge und Störungen separat prüfen.

Eine lokale Batterie ist nicht vorgesehen. Bei Ausfall der zentralen Versorgung erlöschen deshalb Sprache und Notlicht. Die zentrale USV muss die 24-V-Zentrale, den 55-V-PSE-Wandler und den benötigten Netzwerk-/SIP-Pfad versorgen. Ihre Kapazität ist für die geforderte Überbrückungszeit mit Alterungs-/Temperaturreserve zu bemessen.

## Erforderliche Anpassung der Zentrale – ECO COP-PSE14

**Der bisherige, mit Class-13-Magnetik bestückte Zentralenstand ist nicht für diese volle Last freigegeben.** Ein stärkeres Netzteil allein genügt nicht.

1. An beiden SPE-Ports die Class-13-Koppelinduktivität MSD7342 durch MSD1048H-683MED und den Gleichtaktdrosseltyp durch SRF0905A-471Y ersetzen. Neue Landmuster und Platzierung verwenden; kein Austausch auf inkompatiblen Pads.
2. LTC4296-1 für Class14 und maximal 600 mA je freigegebenem Port konfigurieren. SCCP, Inrush, Überlastabschaltung und Wiederanlauf mit dem realen Kabel prüfen. Für zwei Ports mindestens 50 W PSE-Leistungsbudget vorhalten.
3. DDR-120B-48 auf 55 V einstellen und aus einem **separat abgesicherten 24-V-USV-Zweig** speisen. Der bisherige Abgang über J1/4–5 und F1 der Zentrale ist dafür nicht pauschal belastbar. Ein passender T4A-Zweig ist vorläufig vorgesehen; Leitungsquerschnitt, Einschaltstrom und Absicherung abstimmen.
4. Gemeinsame 55-V-Sicherung F2 von T1A auf T1,6A mit nachgewiesener DC-Ausschaltfähigkeit bei mindestens 80 V ändern. Den realen Sicherungstyp sowie Leiterbahnen, Steckverbinder, Shunts und MOSFET-SOA für beide Ports nachrechnen und messen.
5. Neue Zentralenrevision mit diesen größeren Magnetikbauteilen platzieren, routen und erneut ERC/DRC sowie elektrische Musterprüfung durchführen. Die vorhandenen fertigen Zentralenlayouts werden durch dieses COP-Paket nicht stillschweigend zur Class14-Ausführung.

Diese ECO ist die konkrete Schnittstellenvorgabe für die Zentrale, **kein bereits gefertigter oder geprüfter Umbau**. Das COP-Paket umfasst die zwei neuen Sprechstellenentwürfe; die veröffentlichte Zentrale bleibt bis zur Umsetzung der ECO für diesen Vollausbau ungeeignet.

## Anschlussbelegung

| Anschluss | Pins / Funktion |
|---|---|
| J1 | 1 SPE_A, 2 SPE_B; 3 optional CHASSIS/Schirm |
| J750 | 1 GND, 2 ALARM1 potentialfrei NO/NC |
| J760 | 1 GND, 2 ALARM2 potentialfrei NO/NC |
| J770 | 1 GND, 2 CANCEL potentialfrei NO/NC |
| J800 | ALARM1 6–30 V DC, beide Polaritäten |
| J820 | CANCEL 6–30 V DC, beide Polaritäten |
| J850 | 1 Notlicht12V, 2 GND, 3 Piktogramm gelb12V, 4 GND, 5 grün12V, 6 GND, 7 AUX12V, 8 GND |
| J940 | 1 K1 COM, 2 NO, 3 NC; Verfügbarkeit / Leitungsüberwachung |
| J950 | 1 K2 COM, 2 NO, 3 NC; Fernschaltkontakt |
| J30 | 1 Lautsprecher+, 2 Lautsprecher−, BTL: kein Anschluss an Masse |
| J700 | 1 Mikrofon-Bias/Signal, 2 GND; Schirm einseitig an lokales GND |
| J900 | 1 gelbe LED-Anode, 2 Kathode; Treiber / Vorwiderstand auf Hauptplatine |
| J910 | 1 grüne LED-Anode, 2 Kathode |
| J970 | 1 AC-gekoppeltes Audio, 2 GND; externer Hörschleifenverstärker |
| J100 | USB-C / native ESP32-USB-Daten / Konfiguration |
| JP640 | geschlossen RUN; offen SERVICE deaktiviert externen Watchdog für Programmierung |
| J10 | optionaler interner Service-I²C-Anschluss; kein Frontdisplay |
| TP1 | drei unbestückte Messflächen: 1 +5V, 2 +3,3V, 3 GND; keine externe Einspeisung |

Die Potentialfrei-Eingänge dürfen keine fremde Spannung erhalten. Spannungsbehaftete Eingangssignale nur an J800/J820 anschließen. ALARM1 und CANCEL können im Parametrierprofil getrennt als Kontakt oder Spannungseingang ausgewertet werden. Relaiskontakte sind hier für SELV bis 24 V / 1 A vorgesehen; keine Netzspannung. Externe Piktogramme mit 24-V-Nennspannung sind nicht automatisch an den bereitgestellten 12 V nutzbar. Deren Nennspannung vor Austausch prüfen.

USB-C erfordert gegenwärtig eine versorgte SPE-Sprechstelle; VBUS dient der Erkennung. Es gibt keine Rückspeisung in SPE und keine zugesagte USB-Alleinversorgung. Das USB-Konfigurationsprotokoll sowie der neue Audio-/SPE-Treiber müssen für den COP-Hardwarestand integriert werden. Vor Serienbetrieb JP640 auf RUN zurücksetzen.

## Funktionsgleichheit: Hardware und Systemsoftware getrennt prüfen

| Funktion des Einbauziels | ELENA-Hardware | System-/Softwarestatus |
|---|---|---|
| Freisprechen / Gegensprechen | Codec TLV320AIC3100, Elektret, 8-Ω-BTL-Lautsprecher | Codec-/ADIN1110-Treiber und Echoabstimmung am Muster erforderlich |
| Notruftaster / Rufweitergabe | ALARM1 Kontakt und isolierter Spannungseingang | Filterzeit, Prioritäten und Rufzustände in ELENA-Profil implementieren/integrieren |
| Zweiter Alarm / Langdruck / Rettungsende | ALARM2 und CANCEL | Zeitparameter und Quittierungsablauf systemweit validieren |
| Gelb: Ruf / grün: Verbindung | integrierte bzw. verkabelte LEDs sowie geschützte12-V-Piktogramme | Anzeigen nur nach bestätigtem Ruf-/Sprachzustand setzen |
| Verfügbarkeit / Leitungsstörung | K1 fällt bei Reset ab; Watchdog; SPE/Spannungsüberwachung | Link-, Zentrale- und SIP-Erreichbarkeit in Hardwareabstraktion zusammenführen |
| Fernschalten | K2 potentialfrei | Berechtigung und Rückfallzeit in Zentrale vorsehen |
| Hörunterstützung | AC-Audio +12-V-AUX für externen Verstärker | Feldstärke / Normeignung des kompletten Schleifensystems nachweisen |
| Sechs Zielnummern / Ersatzwege | über Zentrale / SIP oder optionale VoLTE-Erweiterung | Rufketten, Zeitabläufe und Rückruf mit Notrufzentrale testen |
| Wiederkehrender Kontrollruf, Ansagen und Identifikation | Speicher/Audio/SPE vorhanden | Steuerung zentral; eigene Ansagen verwenden, Kontrollintervall parametrieren |
| P100 / CPC / DTMF / Rückruf | zentraler SIP-/VoLTE-Pfad | Ende-zu-Ende mit der konkreten Leitstelle prüfen; keine 2N-Firmwareübernahme |
| Originales ServiceTool / 2N-VAS-Zubehör | keine proprietäre Pin-/Protokollkompatibilität zugesagt | eigene USB-Parametrierung / dokumentierte ELENA-Schnittstellen |

Dieser Stand liefert Hardwarequellen und Integrationsvorgaben. Er ersetzt keine fertige getestete COP-Gerätefirmware. Ein mechanischer Ersatz ist erst nach Musterabgleich bestätigt; gleiche Produktfunktionen erst nach den aufgeführten Systemprüfungen. Kein unveränderter Anschluss an eine analoge Telefonleitung oder an das proprietäre 2N-Servicezubehör.

## Inbetriebnahme und Nachweise

1. Vorhandenes COP und Modellrevision vermessen; Bohrbild, Mikrofon-/LED-Lage, Tiefe, Bolzenlänge und Anschlussraum vergleichen. 1:1-Schablone ohne Skalierung drucken und das 50-mm-Kontrollmaß prüfen.
2. Bestehende Telefonleitung vollständig von Telefonnetz/PBX trennen. Aderpaar und Schirm messen; Schleifenwiderstand dokumentieren. SPE-Tauglichkeit des gesamten Kabels prüfen.
3. Bestückte COP-Platine zunächst am strombegrenzten Labor-PSE ohne Verbraucher prüfen: SCCP-Class14, Polaritätsumkehr, 12/5/3,3/1,8 V, Watchdog/Reset und MFVS.
4. Notlicht mit maximaler spezifizierter Last, Kurzschluss, Kaltstart, USV-Übergang und Wiederkehr prüfen; Hardwarefunktion auch bei Reset und abgezogenem Netzwerk nachweisen.
5. Piktogramme, beide Relais, alle Kontakt-/Spannungseingänge und 1-m-XE-Kabel einzeln und gemeinsam prüfen. Schleifenverstärker nur innerhalb des gemeinsamen Budgets betreiben.
6. Sprachpegel, Duplex/Echo, Rückkopplung, Lautsprecherleistung (max1W), Mikrofonbias und Verständlichkeit in der realen Kabine abstimmen. Zwei1,1-Ω-Serienwiderstände begrenzen den Lautsprecherstrom; zusätzlich sichere Codec-Lautstärkegrenze setzen.
7. SIP/VoLTE, Leitstellenidentifikation, Rufkette/Rückruf, Quittierung, Missbrauchsschutz, Kontrollruf und Ausfallzustände mit der Leitstelle abnehmen. Thermik, EMV und anwendbare Aufzugsanforderungen separat qualifizieren.

Reproduzierbare Quellen: `tools/build_cop_model_v01.py`, `build_cop_schematics_v01.py`, `qualify_cop_footprints_v01.py`, `build_cop_pcb_v01.py`, die zugehörigen Export-/Prüfwerkzeuge und `hardware/elena_cop_v01/engineering/`. Die native KiCad-Netzliste ist gegen das elektrische Modell geprüft. Die 1,2-mm-Platine verwendet sechs Kupferlagen im symmetrischen HDI-Aufbau1+4+1. Durchgehende Vias haben mindestens0,50/0,20mm Land/Bohrung (geometrisches Aspektverhältnis6:1). Die gezielten Laservias auf der jeweils bestückten Außenseite (B.Cu–In4.Cu bzw. F.Cu–In1.Cu) besitzen0,25/0,10mm Land/Bohrung und müssen als Via-in-Pad kupfergefüllt und überkupfert ausgeführt werden (IPC4761 TypVII); der nominelle Restring ist0,075mm. Die äußeren Dielektrika sind je75µm dick, der mittlere Kern488µm. Eventuelle vergrabene Vias liegen zwischenIn1.Cu undIn4.Cu. Der Fertiger muss den konkreten Lagenaufbau und die Bohr-/Ätztoleranzen bestätigen. Zusätzlich sind in den gekennzeichneten0805-Abblockkondensatoren und PHY-Widerständen durchgehende Via-in-Pad-Bohrungen0,20mm mit0,50-mm-Land vorgesehen. Diese sowie die0,30-mm-Thermalvias sind zu verfüllen und bündig zu verkappen; die Fertigungsdatei unterscheidet sie von echten Bauteilanschlussbohrungen. Die Bestückungsseiten können sich über solchen bündigen PCB-Vias überlagern; Stecker-/Wandleranschlussdrähte benötigen dagegen freien Raum. Zwischen isoliertem Primär- und Sekundärbereich gelten 3 mm Kupferabstand; am SPE-/Schirmanschluss sind für die zugehörigen Leiter 2 mm festgelegt. ERC/DRC-Berichte beziehen sich nur auf den jeweils protokollierten Dateistand und ersetzen keinen Hardwaretest.

## Dateien und Bearbeitungsstand

Die nativen KiCad-Dateien in `KiCad/E/` und `KiCad/XE/` sind der maßgebende bearbeitbare Stand. Die Hauptplatinen sind elektrisch identisch; die Baugruppen unterscheiden sich durch Frontträger und Kabelsatz. Die eigenen Landmuster und die vollständige Padzuordnung liegen bei. Schaltplan und PCB sind gemeinsam zu öffnen, damit KiCad auch die örtlichen Bibliotheks- und Isolationsregeln lädt.

Die Entwicklungswerkzeuge in `tools/` enthalten einzelne Platzierungs-, Routing- und Korrekturschritte. Sie sind keine Freigabe, ältere Generatorschritte blind über die fertigen Platinen zu schreiben. PDF-/BOM-/Fertigungsexporte sind aus den nativen Dateien und den zugeordneten Modellen ableitbar. Nach elektrischen oder geometrischen Änderungen sind Netzabgleich, native ERC/DRC einschließlich Warnungen und Schaltplanparität erneut vollständig auszuführen.

Gerber- und Bohrdaten werden als Fertigungsvorbereitung geliefert. Vor Bestellung sind insbesondere die Via-in-Pad-Prozesse mit dem Fertiger, konkrete Bestelltypen generischer Passivteile, elektrische Grenzwerte und der Mustervergleich zu bestätigen. Eine erfolgreiche ERC/DRC meldet weder die Firmware noch die reale Funktion oder Normeignung als geprüft.

## Herstellerquellen

- [2N Lift1 Produkt / Varianten](https://www.2n.com/de-DE/produkte/aufzugssysteme/2n-lift-1/)
- [2N Lift1 Handbuch 2.2.0, insbesondere Montage S.27–30 und Anschlüsse](https://wiki.2n.com/download/attachments/123495923/2N_LIFT1_Uzivatelsky_manual_CZ_2.2.0.pdf)
- [ADIN1110: Versorgung, PHY und SPI](https://www.analog.com/media/en/technical-documentation/data-sheets/adin1110.pdf)
- [LTC9111: Class14, MFVS, Klassifizierung, Magnetik](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc9111.pdf)
- [LTC4296-1: PSE](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4296-1.pdf)
- [TLV320AIC3100: Audio-Codec](https://www.ti.com/lit/ds/symlink/tlv320aic3100.pdf)
- [TPS1H200A-Q1: geschützte Lastschalter, Auto-Retry](https://www.ti.com/lit/ds/symlink/tps1h200a-q1.pdf)
- [VISATON K50FL, Artikel2948](https://www.visaton.de/sites/default/files/dd_product/K%2050%20FL_2948-50_0.pdf)
- [VOS618A-3T: Eingangskoppler](https://www.vishay.com/docs/83465/vos618a.pdf)
- [JST GH / SSHL-002T-P0.2](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf)
- [Coilcraft MSD1048H](https://www.coilcraft.com/getmedia/492eebb2-11bb-49ba-b07b-44c830c73f93/msd1048h.pdf)

2N und deren Produktbezeichnungen bleiben Eigentum der jeweiligen Rechteinhaber und dienen hier nur zur Beschreibung des angestrebten Einbaus. Herstellerunterlagen werden verlinkt; deren Original-CAD/PDF-Dateien sind nicht Bestandteil dieser Veröffentlichung.
