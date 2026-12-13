# ELENA Sprechstelle – BoTouch S-V01

© 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger ausdrücklicher schriftlicher Zustimmung. Es gilt die [Projektlizenz](../../LICENSE); Fremd-Footprints behalten ihre eigenen Bedingungen.

Die Sprechstelle verwendet das Standardgehäuse **BOPLA BTK 5.0-9005 FP Set, 78010505.S2** mit bearbeiteter Aluminiumfront. Die bestätigte Bedienung besteht aus einem physischen Notruftaster und einem kleinen OLED-Statusdisplay. Die Verbindung zur Zentrale erfolgt über SPE mit PoDL-Versorgung. Die Mikrofonplatine sitzt unmittelbar hinter der Frontplatte und ist über einen verriegelten sechsadrigen Kabelbaum verbunden.

## Quellen und Unterlagen

- [Hauptplatine in KiCad](KiCad/Hauptplatine/S_Hauptplatine_V01.kicad_pcb), 122 × 80 × 1,6 mm mit lokalem USB-C-Vorsprung; sechs Kupferlagen und 112 elektrische Bauteile.
- [Mikrofonplatine in KiCad](KiCad/Mikrofon/S_Mikrofon_V01.kicad_pcb), 22 × 14 × 0,8 mm; zwei Kupferlagen und vier Bauteile.
- [Vollständiger Stromlauf](KiCad/Hauptplatine/S_Hauptplatine_V01.kicad_sch), einschließlich Mikrofon-Kabelbaum und drei Frontgeräten. Insgesamt 119 elektrische Positionen.
- [A3-Stromlaufplan mit vergrößerten Details](../../output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Stromlauf_A3_V01.pdf).
- [A3-Layouts und Bestückungsdetails](../../output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Layout_A3_V01.pdf), einschließlich Ansicht der Unterseite und Mikrofon-Lötpastenschablone.
- [Mechanik und Montage auf A3](../../output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Mechanik_A3_V01.pdf), [Produktansichten](../../output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Produktbilder_A3_V01.pdf) und [druckbare Explosionszeichnung](../../output/elena_sprechstelle_v01/PDF/ELENA_Sprechstelle_Explosion_A3_V01.pdf).
- [Interaktive Explosionszeichnung online](https://harzmann.github.io/elena_v1/sprechstelle/) und [selbstständige Offline-HTML](../../output/elena_sprechstelle_v01/ELENA_Sprechstelle_Interaktiv.html).
- [Eigene DXF-/SVG-Bearbeitungszeichnungen und STL-Halter](../../output/elena_sprechstelle_v01/CAD/), [Stückliste](Stueckliste.csv), [physische Padzuordnung](engineering/Padzuordnung.csv) und [Gerber-, Bohr- und Bestückungsdaten](Fertigung/).

## Prüfstand

Beide Platinen sind vollständig geroutet. Die nativen KiCad-Prüfungen ergeben jeweils **0 DRC-Regelverletzungen, 0 offene Verbindungen und 0 Schaltplanabweichungen**. Beide Schaltplanprojekte haben **0 ERC-Fehler und 0 ERC-Warnungen**. Die Berichte und SHA-256-Werte der geprüften PCB-Dateien stehen in [engineering/Pruefstand.json](engineering/Pruefstand.json). Keine DRC-Ausnahmen sind eingetragen.

Es handelt sich um einen Hardware-Prototyp. Gehäusepassung, akustische Eigenschaften, PoDL-Start und Leistungsbudget, Temperatur, EMV und Betriebsfirmware sind am Muster zu erproben. Eine einsatzfähige oder zugelassene Aufzug-Notrufanlage ist damit nicht nachgewiesen. Die Gehäusedarstellung ist eine eigene Rekonstruktion aus der [BOPLA-Maßzeichnung](https://www.bopla.de/fileadmin/product_data/Alle_BoTouch/78010505.S2_BTK-5.0-9005-FP.pdf).

## Fertigungs- und Montagehinweise

Die Hauptplatine benötigt einen konventionellen sechslagigen FR4-Aufbau mit 1,6 mm Gesamtdicke; die Mikrofonplatine zwei Lagen bei 0,8 mm. Nominelle Lagenaufbauten sind in den KiCad-Dateien enthalten und vom Leiterplattenhersteller zu bestätigen. Durchkontaktierungen: Bohrung 0,3 mm und Land 0,6 mm. Mindestleiterbreite 0,15 mm, Standardabstand 0,2 mm, Kupfer zu Fräskante 0,5 mm. Die Hauptplatine besitzt getrennte PD_GND- und Sekundär-GND-Flächen; zwischen PD_GND und GND/5 V/3,3 V gilt eine zusätzliche 3-mm-Regel.

Die Schallöffnung des INMP441 ist eine **unmetallisierte Ø0,5-mm-Bohrung** innerhalb des ringförmigen GND-Pads 5. Der Mikrofon-Entwurf verwendet entsprechend dem Landpattern 0,2 mm Mindestabstand zum Bohrloch; tatsächlich bleiben 0,23 mm zum GND-Ring. Zwei getrennte 0,225-mm-Pastenbögen halten die Schallöffnung frei. Dichtung 1,5 mm; keine Beschichtung oder Klebstoff im Schallkanal.

Der ESP32-S3-WROOM-1U-N16R8 ersetzt im neuen Gehäuseentwurf die pin-kompatible WROOM-1-Variante. Für die verdrahtete SPE-Ausführung ist keine Funkantenne bestückt; WLAN/Bluetooth in der Betriebsfirmware deaktivieren. D310 und D311 werden mit langen, isoliert geführten Anschlüssen auf der B-Seite montiert. Der B.Fab-Plan zeigt diese Seite gespiegelt.

W1 ist 50 mm lang und verbindet J40/J41 1:1: **3V3, GND, BCLK, GND, WS, SD**. Beim OLED-Kabel J10 → STEMMA QT sind die Versorgungskontakte gekreuzt: **1→2, 2→1, 3→3, 4→4**. Der Lautsprecherausgang ist BTL; SPK_N darf nicht an GND oder CHASSIS angeschlossen werden. CHASSIS wird separat an Aluminiumfront und Stahlhaube gebondet. Die Hauptplatine sitzt auf einer kupferfreien FR4-Halteplatte mit isolierenden M2,5-Distanzhaltern.

Logo: einfarbig mit transparentem Hintergrund, 9,385 × 12 mm, links 5 mm und oben 2 mm von der Aluminiumfront; rechts davon nur „Sprechstelle“. Front vor dem Einkleben bearbeiten und bedrucken. Wartung erfolgt von hinten.
