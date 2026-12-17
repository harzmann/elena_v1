"""Reproducible 25-piece net engineering cost model, not an accepted quote.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Supplier tier prices, native assembly quantities and explicit budget allowances.
"""
from pathlib import Path
import json,csv,shutil,hashlib
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1];LAB=Path.home()/'AppData/Local/Temp/notruf-pcb-elektrisch-v02';O=ROOT/'output/elena_kosten_v05/Kalkulation';O.mkdir(parents=True,exist_ok=True)
from price_elena_opt05_bom import material_prices
materials=material_prices(ROOT,LAB,O)
Q=25;FX=.94;names={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G/LTE'}
sources={
 'jlc_fees':'https://jlcpcb.com/help/article/pcb-assembly-price',
 'ltc4296':'https://www.digikey.de/en/products/detail/analog-devices-inc/LTC4296AUK-1-PBF/18587613',
 'adin2111':'https://www.digikey.be/en/products/detail/analog-devices-inc/ADIN2111BCPZ-R7/15906312',
 'adin1110':'https://www.digikey.de/de/products/detail/analog-devices-inc/ADIN1110BCPZ-R7/14290681',
 'ltc9111':'https://www.digikey.de/en/products/detail/analog-devices-inc/LTC9111RMSE-PBF/17154251',
 'lt3748':'https://www.digikey.it/en/products/detail/analog-devices-inc/LT3748HMS-TRPBF/2440857',
 'ddr120':'https://www.digikey.de/en/products/detail/mean-well-usa-inc/DDR-120B-48/8591544',
 'ddr_spec':'https://www.meanwell.com/Upload/PDF/DDR-120/DDR-120-SPEC.PDF',
 'ec200':'https://jlcpcb.com/partdetail/Quectel-EC200UEUAA_N05SGNSA/C2942341',
 'lm76005':'https://www.digikey.de/en/products/detail/texas-instruments/LM76005RNPR/13174053',
 'inductor':'https://www.digikey.de/de/products/detail/bourns-inc/SRP1265A-6R8M/4876631'}
blocks=[];inventory={};summaries=[]
def add(v,label,lo,hi,basis,source=''):
 blocks.append(dict(Variant=v,Block=label,EUR_per_board_low=round(lo,4),EUR_per_board_high=round(hi,4),EUR_for_25_low=round(lo*Q,2),EUR_for_25_high=round(hi*Q,2),Basis=basis,Source=source))
for v in names:
 s=LAB/'OPT5'/v;inv=json.loads((s/'OPT05_Cost_Inventory.json').read_text());inventory[v]=inv;shutil.copy2(s/'OPT05_Cost_BOM.csv',O/(v+'_BOM_25.csv'))
 sides=len(inv['populated_sides']);joints=inv['smd_solder_lands_per_board'];xr=len(inv['xray_candidate_refs']);xqty=xr*Q;rate=.82 if xqty<=50 else .49 if xqty<=200 else .33 if xqty<=500 else .25
 setup=25.56*sides;stencil=8.21*sides;fixture=16.42;placement=.45;pack=.5+.00003*{'Z':181,'E':84.5,'XE':84.5,'M':88.8}[v]*Q
 low=(setup+stencil+fixture+placement+pack+1.53*inv['unique_mpns'])/Q+max(.48,.0016*joints)+xr*rate
 high=(setup+stencil+fixture*sides+placement+pack+1.53*inv['mpns_counted_per_side']+14.93+2*4.93)/Q+max(.48,.0016*joints)+xr*rate
 add(v,'Material from exact native BOM: snapshots + explicit line allowances',materials[v]['low'],materials[v]['high'],'See '+v+'_Materialpreise_25.csv; historical prices, upper includes 15% price uncertainty; not a current supplier quote')
 add(v,'4-layer conventional PCB / ENIG',{'Z':2.5,'E':2,'XE':2,'M':1.5}[v],{'Z':5,'E':4,'XE':4,'M':3}[v],'Engineering allowance; standard online PCB price to be refreshed')
 add(v,'Procurement / attrition / consignment / transport allowance',{'Z':6,'E':5,'XE':5,'M':2}[v],{'Z':10,'E':9,'XE':9,'M':4}[v],'Engineering allowance; not a confirmed upper bound')
 add(v,'Standard SMT assembly incl. setup / stencil / feeders / X-ray',low*FX,high*FX,'Calculated from native BOM and solder lands; high includes separate per-side feeders, second fixture, conditional handling and optional storage',sources['jlc_fees'])
 own=[b for b in blocks if b['Variant']==v];l=sum(q['EUR_per_board_low'] for q in own);h=sum(q['EUR_per_board_high'] for q in own)
 summaries.append(dict(Variant=v,Scope='Bestückte Platine',Per_unit_low=round(l,2),Per_unit_high=round(h,2),Lot_25_low=round(l*Q,2),Lot_25_high=round(h*Q,2)))
add('A2','Mean Well DDR-120B-48 adjusted to 55 V',52.3932,52.3932,'Public 25-tier, off-board DIN converter',sources['ddr120'])
add('A2','Independent UPS branch fuse / holder / wiring',8,15,'Engineering allowance; final fuse, conductor and cabinet temperature coordination required')
z=next(x for x in summaries if x['Variant']=='Z');a2lo=60.3932;a2hi=67.3932
summaries.append(dict(Variant='Z+A2',Scope='Zentrale + 55-V-Wandler + Absicherung',Per_unit_low=round(z['Per_unit_low']+a2lo,2),Per_unit_high=round(z['Per_unit_high']+a2hi,2),Lot_25_low=round(z['Lot_25_low']+25*a2lo,2),Lot_25_high=round(z['Lot_25_high']+25*a2hi,2)))
for name,data in [('Kostenbloecke_25.csv',blocks),('Kostenuebersicht_25.csv',summaries)]:
 with (O/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
proof=dict(date='2026-12-17',quantity_each=25,currency='EUR',net=True,planning_EUR_per_USD=FX,FX_is_assumption_not_live_quote=True,public_sources=sources,native_assembly_inventory=inventory,summary=summaries,material_price_coverage=materials,price_quality='Every native BOM group has a documented historical price or explicit nonzero estimate; not a current fully quoted BOM or binding JLC quotation',supplier_stock_allocated=False,ordered=False,excluded=['VAT','Existing 24-V UPS and cabinet','Speaker mechanical mounting / external microphone and speaker / light guides','Enclosures, antennas, SIM, emergency lights and field harnesses','Firmware flashing and end-of-line functional test','Development, certification and EMC tests'],remaining_quote_items=['All BOM line prices and actual shared procurement quantities / overage','JLC consignment receiving, packaging, tube/tray feeding and attrition','Standard online PCB parameters and panel quantity / price','Standard online component mapping / polarity / rotation and X-ray price','Freight, import treatment and final FX','Functional-test fixture and programming quote'])
(O/'Kalkulationsbasis.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
lines=['# ELENA OPT-05 – Kalkulation für 25 bestückte Platinen je Baugruppe','','Copyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.','','**Netto-Planungskalkulation, kein bestätigtes JLCPCB-Angebot.** Stand 17.12.2026. Öffentliche Staffelpreise sind Momentaufnahmen; übrige Materialblöcke sind ausdrücklich Budgetansätze. Nicht jede BOM-Zeile ist verbindlich bepreist. Lieferbestände sind nicht reserviert.','','| Baugruppe | je Stück | 25 Stück |','|---|---:|---:|']
for q in summaries:lines.append(f"| {q['Variant']} – {q['Scope']} | {q['Per_unit_low']:.2f}–{q['Per_unit_high']:.2f} € | {q['Lot_25_low']:.2f}–{q['Lot_25_high']:.2f} € |")
lines+=['','Die vollständige native BOM ist zeilenweise kalkuliert. Historische JLC-Komponentenpreise aus den Rohdaten sind USD, werden je MPN nur einmal pro Stück angesetzt und mit der Planungsannahme umgerechnet. DigiKey-Preise und aktuelle öffentliche Staffelanker sind separat gekennzeichnet. Fehlende exakte Preise erhalten ausdrücklich markierte, nicht-null Budgetansätze. Der obere Materialansatz enthält für Preis-Momentaufnahmen 15 Prozent Unsicherheit. Die Zielbudgets für Zentrale und COP müssen gegen diese neue Spanne geprüft werden; der externe 55-V-Wandler kommt zur Zentralenplatine hinzu.','','Die Montagegebühren werden aus den tatsächlichen Stücklisten, Bestückungsseiten und Lötstellen abgeleitet. USD werden mit einer **Planungsannahme von 0,94 EUR/USD** umgerechnet. Standard-PCBA berechnet auch Basic-Feeder. LTE ist einseitig, die übrigen Baugruppen bleiben beidseitig bestückt. Die Spanne berücksichtigt unsichere Wiederverwendung von Feedern, Vorrichtungen und bedingte Gebühren.','','Der DDR-120B-48 wird separat auf Hutschiene montiert und auf 55 V eingestellt. 25 Wandler kosten nach öffentlicher Staffel 1.309,83 € netto; Absicherung und Verdrahtung sind zusätzlich enthalten. Es bleibt bei zentraler 24-V-USV, zwei SPE-Ports Klasse 14 und vollständiger Versorgung beider COP-Varianten.','','Ausnahmen und fehlende Angebotspositionen stehen in `Kalkulationsbasis.json`. Die Vollstücklisten, zeilenweisen Materialpreise, Preisabdeckung und Blockansätze je 25 Platinen sind als CSV/JSON beigefügt. MOQ-bedingte Großrollenangebote ohne ausreichenden Bestand wurden nicht als verfügbare Kleinmengenpreise übernommen; F1 nutzt den Mouser-Cut-Tape-Ansatz. Geteilte Beschaffungsmengen und aktuelle Beistellkosten sind im normalen Online-Angebot zu ermitteln. Eine individuelle Prozessbestätigung ist nicht vorgesehen. Für COP-E sind Lautsprechermontage und Drahtanschluss ein mechanischer Arbeitsschritt außerhalb des SMT-Preises. Die Notbeleuchtung selbst gehört nicht zur PCB-Stückliste.','','## Preisquellen']
lines += [f'- [{n}]({u})' for n,u in sources.items()]
(O/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
pdfmetrics.registerFont(TTFont('Elena','C:/Windows/Fonts/arial.ttf'));pdfmetrics.registerFont(TTFont('ElenaBold','C:/Windows/Fonts/arialbd.ttf'))
W,H=landscape(A3);c=canvas.Canvas(str(O/'ELENA_OPT05_Kalkulation_A3.pdf'),pagesize=(W,H));c.setTitle('ELENA OPT-05 Kalkulation 25 bestückte Platinen');c.setAuthor('Jörg Harzmann')
c.setFont('ElenaBold',18);c.drawString(35,H-45,'ELENA | OPT-05 | Kostenplanung für je 25 bestückte Platinen')
c.setFont('Elena',11);c.drawString(35,H-70,'Netto EUR | Stand 17.12.2026 | öffentliche Preise + Budgetansätze | kein bestätigtes JLCPCB-Angebot')
y=H-120
for q in summaries:
 c.setFont('ElenaBold',12);c.drawString(40,y,q['Variant']);c.setFont('Elena',11);c.drawString(130,y,q['Scope']);c.drawRightString(870,y,f"{q['Per_unit_low']:.2f} – {q['Per_unit_high']:.2f} €/Stück");c.drawRightString(W-40,y,f"{q['Lot_25_low']:.2f} – {q['Lot_25_high']:.2f} €/25 Stück");y-=37
y-=15;c.setFont('ElenaBold',12);c.drawString(40,y,'Bestückung anhand nativer BOM, Bestückungsseiten und Lötstellen');y-=25
for v,q in inventory.items():
 c.setFont('Elena',11);c.drawString(40,y,f"{names[v]}: {q['populated_references']} Bauteile | {q['unique_mpns']} MPN | {q['smd_solder_lands_per_board']} Lötlands | "+str(q['populated_sides']));y-=22
for text in ['55-V-Stufe: DDR-120B-48, 52,3932 €/Stück (25er Staffel), plus 8–15 € Absicherung/Verdrahtung.', 'Zentrale: 24-V-USV; Wandler separater abgesicherter Abzweig, keine Speisung über den 3,15-A-AUX-Abgang.', 'Nicht enthalten: USV, Gehäuse, Feldgeräte, Lautsprechermontage, Programmierung, Funktionsprüfung und Zulassung.', 'Für einen belastbaren Endpreis fehlen vollständige Zeilenangebote, Beistellkosten, Standard-Online-Angebot und Fracht.', 'Keine Reservierung, Beschaffung oder Bestellung ausgelöst. Detailansätze und Quellen: beiliegende CSV/JSON/README.']:
 y-=24;c.setFont('Elena',10);c.drawString(40,y,text)
c.setFont('Elena',8);c.drawString(35,25,'© 2026 Jörg Harzmann | Kommerzielle Nutzung nur mit vorheriger Zustimmung. | Planungsannahme 0,94 EUR/USD');c.save()
print(json.dumps(summaries,indent=2))
