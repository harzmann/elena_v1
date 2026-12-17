# ELENA OPT-05 – Kalkulation für 25 bestückte Platinen je Baugruppe

Copyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.

**Netto-Planungskalkulation, kein bestätigtes JLCPCB-Angebot.** Stand 17.12.2026. Öffentliche Staffelpreise sind Momentaufnahmen; übrige Materialblöcke sind ausdrücklich Budgetansätze. Nicht jede BOM-Zeile ist verbindlich bepreist. Lieferbestände sind nicht reserviert.

| Baugruppe | je Stück | 25 Stück |
|---|---:|---:|
| Z – Bestückte Platine | 129.06–172.78 € | 3226.40–4319.59 € |
| E – Bestückte Platine | 124.41–162.87 € | 3110.20–4071.76 € |
| XE – Bestückte Platine | 119.01–156.87 € | 2975.20–3921.83 € |
| M – Bestückte Platine | 31.87–44.84 € | 796.64–1121.10 € |
| Z+A2 – Zentrale + 55-V-Wandler + Absicherung | 189.45–240.17 € | 4736.23–6004.42 € |

Die vollständige native BOM ist zeilenweise kalkuliert. Historische JLC-Komponentenpreise aus den Rohdaten sind USD, werden je MPN nur einmal pro Stück angesetzt und mit der Planungsannahme umgerechnet. DigiKey-Preise und aktuelle öffentliche Staffelanker sind separat gekennzeichnet. Fehlende exakte Preise erhalten ausdrücklich markierte, nicht-null Budgetansätze. Der obere Materialansatz enthält für Preis-Momentaufnahmen 15 Prozent Unsicherheit. Die Zielbudgets für Zentrale und COP müssen gegen diese neue Spanne geprüft werden; der externe 55-V-Wandler kommt zur Zentralenplatine hinzu.

Die Montagegebühren werden aus den tatsächlichen Stücklisten, Bestückungsseiten und Lötstellen abgeleitet. USD werden mit einer **Planungsannahme von 0,94 EUR/USD** umgerechnet. Standard-PCBA berechnet auch Basic-Feeder. LTE ist einseitig, die übrigen Baugruppen bleiben beidseitig bestückt. Die Spanne berücksichtigt unsichere Wiederverwendung von Feedern, Vorrichtungen und bedingte Gebühren.

Der DDR-120B-48 wird separat auf Hutschiene montiert und auf 55 V eingestellt. 25 Wandler kosten nach öffentlicher Staffel 1.309,83 € netto; Absicherung und Verdrahtung sind zusätzlich enthalten. Es bleibt bei zentraler 24-V-USV, zwei SPE-Ports Klasse 14 und vollständiger Versorgung beider COP-Varianten.

Ausnahmen und fehlende Angebotspositionen stehen in `Kalkulationsbasis.json`. Die Vollstücklisten, zeilenweisen Materialpreise, Preisabdeckung und Blockansätze je 25 Platinen sind als CSV/JSON beigefügt. MOQ-bedingte Großrollenangebote ohne ausreichenden Bestand wurden nicht als verfügbare Kleinmengenpreise übernommen; F1 nutzt den Mouser-Cut-Tape-Ansatz. Geteilte Beschaffungsmengen und aktuelle Beistellkosten sind im normalen Online-Angebot zu ermitteln. Eine individuelle Prozessbestätigung ist nicht vorgesehen. Für COP-E sind Lautsprechermontage und Drahtanschluss ein mechanischer Arbeitsschritt außerhalb des SMT-Preises. Die Notbeleuchtung selbst gehört nicht zur PCB-Stückliste.

## Preisquellen
- [jlc_fees](https://jlcpcb.com/help/article/pcb-assembly-price)
- [ltc4296](https://www.digikey.de/en/products/detail/analog-devices-inc/LTC4296AUK-1-PBF/18587613)
- [adin2111](https://www.digikey.be/en/products/detail/analog-devices-inc/ADIN2111BCPZ-R7/15906312)
- [adin1110](https://www.digikey.de/de/products/detail/analog-devices-inc/ADIN1110BCPZ-R7/14290681)
- [ltc9111](https://www.digikey.de/en/products/detail/analog-devices-inc/LTC9111RMSE-PBF/17154251)
- [lt3748](https://www.digikey.it/en/products/detail/analog-devices-inc/LT3748HMS-TRPBF/2440857)
- [ddr120](https://www.digikey.de/en/products/detail/mean-well-usa-inc/DDR-120B-48/8591544)
- [ddr_spec](https://www.meanwell.com/Upload/PDF/DDR-120/DDR-120-SPEC.PDF)
- [ec200](https://jlcpcb.com/partdetail/Quectel-EC200UEUAA_N05SGNSA/C2942341)
- [lm76005](https://www.digikey.de/en/products/detail/texas-instruments/LM76005RNPR/13174053)
- [inductor](https://www.digikey.de/de/products/detail/bourns-inc/SRP1265A-6R8M/4876631)
