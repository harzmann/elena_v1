"""Verify and bundle only the explicitly selected public OPT05 CAD deliverables.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Local archive generation; no publication, upload or order.
"""
from pathlib import Path
import json, hashlib, zipfile, shutil, csv, re
import pymupdf as fitz

R=Path(__file__).resolve().parents[1]
O=R/'output/elena_kosten_v05'
H=R/'hardware/elena_kosten_v05'
N={'Z':'Zentrale','E':'COP-E','XE':'COP-XE','M':'4G-LTE'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks={}
for v,name in N.items():
    dest=O/name
    native=H/'KiCad'/v
    # Intermediate routing reports remain in LAB; publish only final proofs.
    for intermediate in native.glob('OPT05_*.json'):
        if intermediate.name not in ['OPT05_Native_Check.json','OPT05_Cost_Inventory.json']:
            assert intermediate.parent.resolve()==native.resolve()
            intermediate.unlink()
    proof=json.loads((dest/'Pruefstand.json').read_text())
    assert proof['all_native_counts_zero'] and all(q==0 for q in proof['counts'].values()),name
    for fn,digest in proof['source_sha256'].items():
        assert sha(native/fn)==digest,(name,fn,'source changed after check')
    pcb=next(native.glob('*.kicad_pcb'))
    process=json.loads((dest/'Fertigungsdaten/SMT_Process_Audit.json').read_text())
    assert process['pcb_sha256']==sha(pcb)
    assert process['copper_layers']==4 and process['all_vias_mechanical_through']
    assert process['minimum_via_drill_mm']>=.3
    for key in ['THT_component_leads','thermal_via_pads','paste_over_any_via_holes','untented_vias']:
        assert not process[key],(name,key)
    standard=json.loads((dest/'Fertigungsdaten/Standard_Process_Audit.json').read_text())
    assert standard['pcb_sha256']==sha(pcb) and standard['standard_process_geometry_passed']
    assert not standard['individual_supplier_process_approval_required']
    copper=[]
    for file in (dest/'Fertigungsdaten/Gerber').iterdir():
        match=re.search(rb'%TF\.FileFunction,Copper,L(\d+),',file.read_bytes()[:4096])
        if match:copper.append((file.name,int(match.group(1))))
    assert len(copper)==4 and {n for _,n in copper}=={1,2,3,4},(name,'Gerber copper layer mismatch',copper)
    for kind,pages in [('Layout',6),('Stromlaufplan',1 if v=='M' else 3)]:
        pdf=dest/f'ELENA_{name}_{kind}_A3_OPT05.pdf'
        d=fitz.open(pdf)
        assert len(d)==pages
        for page in d:
            assert abs(page.rect.width*25.4/72-420)<.02 and abs(page.rect.height*25.4/72-297)<.02
            if kind=='Layout':
                assert sha(pcb) in page.get_text()
                assert '1:1' in page.get_text()
        d.close()
    manifest=json.loads((dest/'Manifest_SHA256.json').read_text())
    for fn,digest in manifest.items():
        assert sha(dest/fn)==digest,(name,fn,'export manifest mismatch')
    checks[v]=dict(variant=name,counts=proof['counts'],pcb_sha256=sha(pcb),layers=4,minimum_via_drill_mm=process['minimum_via_drill_mm'],process_geometry_passed=True,standard_process_geometry_passed=True,individual_process_approval_required=False,schematic_A3_pages=1 if v=='M' else 3,layout_A3_pages=6,supplier_or_functional_release=False)

cost=json.loads((O/'Kalkulation/Kalkulationsbasis.json').read_text())
for v in N:
    assert cost['native_assembly_inventory'][v]['pcb_sha256']==checks[v]['pcb_sha256'],(v,'cost inventory is not the final PCB')
    inv=Path.home()/'AppData/Local/Temp/notruf-pcb-elektrisch-v02/OPT5'/v/'OPT05_Cost_Inventory.json'
    shutil.copy2(inv,H/'KiCad'/v/inv.name)
for v,name in N.items():
    dest=O/name
    with zipfile.ZipFile(dest/f'ELENA_{name}_OPT05_KiCad.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((H/'KiCad').rglob('*')):
            if p.is_file() and (p.relative_to(H/'KiCad').parts[0] not in N or p.relative_to(H/'KiCad').parts[0]==v):
                z.write(p,'KiCad/'+p.relative_to(H/'KiCad').as_posix())
    manifest={p.relative_to(dest).as_posix():sha(p) for p in dest.rglob('*') if p.is_file() and p.name!='Manifest_SHA256.json'}
    (dest/'Manifest_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
price={q['Variant']:q for q in cost['summary']}
total_lo=sum(price[q]['Lot_25_low'] for q in ['Z+A2','E','XE','M'])
total_hi=sum(price[q]['Lot_25_high'] for q in ['Z+A2','E','XE','M'])
shutil.copy2(H/'engineering/OPT05_Aenderungen.md',O/'Technische_Aenderungen.md')
shutil.copy2(R/'LICENSE',O/'LICENSE')
lines=['# ELENA OPT-05 – vierlagige Kostenoptimierung','','Copyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.','','CAD-Abschlussstand: Zentrale, COP-E, COP-XE und LTE sind vollständig verbunden. Native KiCad-ERC/DRC, offene Verbindungen und Schaltplanparität: **jeweils 0**. Vier Kupferlagen, mechanische Durchkontaktierungen ab 0,30 mm Bohrung / 0,45 mm Kupferland, keine Laser-/Blind-/Buried-Vias. Die geometrische Prüfung findet keine Via-Bohrung in offenen SMD-Lötpastenflächen. Es wurde nichts bestellt.','','## A3-Unterlagen und Quellen','','| Baugruppe | Stromlaufplan | Bestückung / vier Kupferlagen, 1:1 | Native KiCad-Daten |','|---|---|---|---|']
for v,name in N.items():
    lines.append(f'| {name} | [PDF, {1 if v=="M" else 3} A3-Blatt/Blätter]({name}/ELENA_{name}_Stromlaufplan_A3_OPT05.pdf) | [PDF, 6 A3-Blätter]({name}/ELENA_{name}_Layout_A3_OPT05.pdf) | [KiCad-ZIP]({name}/ELENA_{name}_OPT05_KiCad.zip) |')
lines+=['','Layouts ohne Detailvergrößerungen, mit 50-mm-Kontrollmaß. Beim Drucken „Tatsächliche Größe / 100 %“ wählen. Rückseitige Bestückung ist gespiegelt und beschriftet. Die äußeren Kupferlagen zeigen die gekennzeichnete Draufsicht. Zentrale und COP-Varianten sind beidseitig bestückt; LTE ist vollständig einseitig bestückt.','','- [Standardfertigung ohne individuelle Prozessbestätigung](Standardfertigung.md)','- [24-V-/55-V-Systemverdrahtung, A3](ELENA_OPT05_Versorgung_A3.pdf)','- [Technische Änderungen, Lastbudget und Prüfgrenzen](Technische_Aenderungen.md)','- [Prüfprotokoll über alle vier Baugruppen](Abschlusspruefung.json)','- [Kalkulation, Preisgrundlagen und Voll-BOMs](Kalkulation/README.md)','- [Kostenübersicht als A3-PDF](Kalkulation/ELENA_OPT05_Kalkulation_A3.pdf)','','## Netto-Kostenplanung für je 25 bestückte Platinen','','**Planungsspanne, kein verbindliches JLCPCB-Angebot.** Jede native MPN-Gruppe hat einen dokumentierten Preisstand oder einen ausdrücklich gekennzeichneten Budgetansatz. Historische JLC-Rohpreise sind USD; verwendete Planungsumrechnung: 0,94 EUR/USD. Aktuelle Bestände sind nicht reserviert.','','| Baugruppe / Umfang | je Stück, netto | Los mit 25 Stück, netto |','|---|---:|---:|']
for key in ['Z','E','XE','M','Z+A2']:
    q=price[key]
    lines.append(f'| {N.get(key,key)} – {q["Scope"]} | {q["Per_unit_low"]:.2f}–{q["Per_unit_high"]:.2f} € | {q["Lot_25_low"]:.2f}–{q["Lot_25_high"]:.2f} € |')
lines += ['',f'**Alle vier Lose einschließlich 25 externer 55-V-Wandler und deren Absicherung: {total_lo:.2f}–{total_hi:.2f} € netto.** Die Zentralenplatine wird dabei genau einmal gerechnet. Stückpreise sind gerundet.','','Die früheren Zielbudgets sind für Zentrale und COP nicht über die gesamte Spanne abgesichert. Das LTE-Budget hat weiterhin Spielraum. Der DDR-120B-48 sitzt separat auf der Hutschiene, wird auf 55,0 V eingestellt und benötigt einen eigenen abgesicherten USV-Abzweig. Das 13,8-W-Lastbudget je COP einschließlich Notbeleuchtung bleibt erhalten.','','Nicht enthalten sind die vorhandene USV, Gehäuse, externe Audio-/Feldgeräte, Lautsprechermontage, Antennen/SIM, Programmierung, Funktionsprüfung und Zulassung. Vollständige aktuelle Zeilenangebote, Beistell-/Übermengenkosten, Online-Angebot, Bauteilzuordnung und Transport sind vor einer Bestellung abzugleichen. Die obere Planungsspanne ist keine Lieferantengarantie.','','## Fertigungsdaten','','Je Baugruppe liegen `JLC_BOM.csv`, `JLC_CPL.csv`, `Beschaffung_25_Stueck.csv`, ein Gerber-/Bohrdaten-ZIP und die vollständigen Prüf-/Bestückungs-/Padzuordnungsdaten unter `Fertigungsdaten/`. Die Mengenplanung lautet 25 Platinen und 25 bestückte Platinen je Typ. Die Auslegung verwendet Standard-FR-4, vier Lagen, grüne Lötstoppmaske, ENIG und beidseitig abgedeckte mechanische Durchkontaktierungen mit 0,30–0,40 mm Bohrung. Die Lötpastenflächen lassen alle Via-Bohrungen frei; Sonderfüllung, Kupferkappen, HDI und eine individuelle Prozessbestätigung sind nicht vorgesehen. Die dokumentierten Hersteller-Pin-1- und Modellnullpunkte dienen der normalen Online-Bestückungszuordnung. Bestellparameter und geometrischer Nachweis liegen unter `Fertigungsdaten/JLC_Standard_Order_Parameters.json` und `Standard_Process_Audit.json`. COP-E benötigt nach dem SMT-Prozess die mechanische Lautsprechermontage; für COP-XE sind externe anschließbare Audioelemente vorgesehen.','','Die CAD-Prüfungen ersetzen keine thermische, EMV-, Notruf-, Isolations- oder Netzbetreiberqualifikation. Die vollständigen Prüfgrenzen stehen im technischen Änderungsbericht.','','## Lizenz','','Copyright 2026 Jörg Harzmann. Jegliche kommerzielle Nutzung erfordert vorherige Zustimmung. Rechte an Herstellerunterlagen und Bauteilbibliotheken bleiben bei den jeweiligen Rechteinhabern.']
(O/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
hw_text='# ELENA OPT-05 – Kostenoptimierung\n\nCopyright 2026 Jörg Harzmann. Kommerzielle Nutzung nur mit vorheriger Zustimmung.\n\nVier Kupferlagen, mechanische Signalvias 0,30/0,45 mm, zentrale 24-V-/55-V-SPE-Versorgung für beide COP-Varianten. LTE ist einseitig, Zentrale und COP sind beidseitig bestückt.\n\n**CAD-Abschluss: alle vier Baugruppen vollständig verbunden; native ERC/DRC, offene Verbindungen und Schaltplanparität jeweils null.** Die dokumentierten Standard-Prozessgrenzen sind geometrisch geprüft; eine individuelle Prozessbestätigung ist nicht Voraussetzung. Die interne funktionale Qualifikation bleibt erforderlich. Es wurde nichts bestellt.\n\n- [A3-Unterlagen, Fertigungsdaten und Kalkulation](../../output/elena_kosten_v05/README.md)\n- [Technische Änderungen](engineering/OPT05_Aenderungen.md)\n- [Verbindliche Zielvorgaben](engineering/Zielvorgaben.json)\n- Native Projekte und gemeinsame Bibliotheken: `KiCad/`\n\nDie älteren versiegelten Fertigungsstände bleiben unverändert.\n'
(H/'README.md').write_text(hw_text,encoding='utf-8')
(O/'Abschlusspruefung.json').write_text(json.dumps(dict(variants=checks,quantity_each=25,total_net_planning_low=round(total_lo,2),total_net_planning_high=round(total_hi,2),ordered=False,uploaded=False,published=False),ensure_ascii=False,indent=2)+'\n')
manifest={p.relative_to(O).as_posix():sha(p) for p in sorted(O.rglob('*')) if p.is_file() and p.name not in ['Gesamtmanifest_SHA256.json','ELENA_OPT05_Gesamtpaket.zip']}
(O/'Gesamtmanifest_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
with zipfile.ZipFile(O/'ELENA_OPT05_Gesamtpaket.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(O.rglob('*')):
        if p.is_file() and p.name!='ELENA_OPT05_Gesamtpaket.zip':z.write(p,'Unterlagen/'+p.relative_to(O).as_posix())
    for p in sorted(H.rglob('*')):
        if p.is_file():z.write(p,'Quellen/hardware/elena_kosten_v05/'+p.relative_to(H).as_posix())
    for pattern in ['*elena_opt05*.py']:
        for p in sorted((R/'tools').glob(pattern)):z.write(p,'Quellen/tools/'+p.name)
print('OPT05 checked, four native projects and all A3 documents bundled; no publication or order')
