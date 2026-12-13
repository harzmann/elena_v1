"""Read authoritative native COP-V02 pads/positions, heights and manufacturing data.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,csv,sys,collections,hashlib
import pcbnew as k
S=Path('/work/COP2');v=sys.argv[1];p=S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb';b=k.LoadBoard(str(p));model=json.loads((S/f'engineering/Schaltungsmodell_{v}.json').read_text());pd={p['ref']:p for sh in model['sheets'] for p in sh['parts']};out=[];ledger=[];mounts=[]
def height(ref,fp):
 if ref=='MIC1':return 4.65
 if ref in ['D980','D981']:return 8.6
 if ref=='U41':return 10.2
 if 'CP_Elec_10x10.5' in fp:return 10.5
 if 'CP_Elec_6.3x5.8' in fp:return 6.1
 if 'CP_Elec_6.3x7.7' in fp:return 8.0
 if 'PhoenixContact_MC' in fp:return 7.25
 if 'JST_GH' in fp:return 4.1
 return {'J100':3.26,'U10':3.2,'K1':5.2,'K2':5.2,'L400':5.5,'L401':5.5,'L600':3,'L620':3,'T400':4.8}.get(ref,2.8 if 'C_1210' in fp else 1.5 if 'C_0805' in fp else 1)
for f in b.GetFootprints():
 ref=f.GetReference();fp=str(f.GetFPID().GetLibItemName())
 if ref.startswith('H'):
  pad=next(iter(f.Pads()));mounts.append({'ref':ref,'center':[pad.GetPosition().x/1e6,pad.GetPosition().y/1e6],'drill':pad.GetDrillSize().x/1e6});continue
 a=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not a:a=[f.GetBoundingBox(False,False)]
 bb=[min(q.GetX() for q in a)/1e6,min(q.GetY() for q in a)/1e6,max(q.GetRight() for q in a)/1e6,max(q.GetBottom() for q in a)/1e6]
 record={'ref':ref,'value':f.GetValue(),'footprint':fp,'center':[(bb[0]+bb[2])/2,(bb[1]+bb[3])/2],'origin':[f.GetPosition().x/1e6,f.GetPosition().y/1e6],'angle':f.GetOrientationDegrees(),'side':'F' if f.GetLayer()==k.F_Cu else 'B','courtyard':bb,'height_mm':height(ref,fp),'pads':[]}
 for idx,pad in enumerate(f.Pads(),1):
  n=pad.GetNumber()
  if not n:continue
  pt={'pin':n,'net':pad.GetNetname(),'x':pad.GetPosition().x/1e6,'y':pad.GetPosition().y/1e6,'drill_mm':pad.GetDrillSize().x/1e6};record['pads'].append(pt)
  item=pd[ref];pin=next(q for q in item['pins'] if q['num']==n);isvip=0<pad.GetDrillSize().x<k.FromMM(.3);candidates=[row[0] for row in item.get('physical_pad_ledger',[]) if row[1]==n and str(row[0]).startswith('VIP')==isvip]
  physical=candidates[0] if candidates else ('PCB-VIP'+n if isvip else n)
  ledger.append([ref,f.GetValue(),str(f.GetFPID().GetUniStringLibId()),idx,physical,n,pin['name'],pad.GetNetname(),pin['net'],pt['x'],pt['y'],pt['drill_mm'],record['side']])
 out.append(record);pd[ref]['footprint']='COP:'+fp
 if ref in ['MIC1','D980','D981','J30'] and v=='E':
  pd[ref]['physical_pad_ledger']=[[x['pin'],x['pin'],x['x']-f.GetPosition().x/1e6,x['y']-f.GetPosition().y/1e6] for x in record['pads']]
  pd[ref]['footprint_note']={'MIC1':'CMA-4544PF-W 2020 drawing; top/component view mirrors terminal view: Term1 positive(-2,-1.27), Term2 case/GND(-2,+1.27); pitch2.54mm; hand solder only.','D980':'Kingbright L-53LYD: physical/logical1 cathode,2 anode; pitch2.54mm.','D981':'Kingbright L-53LGD: physical/logical1 cathode,2 anode; pitch2.54mm.','J30':'Two own SMT solder lands, pitch3.50mm;1SPK_P,2SPK_N; permanent AWG26 wires to PCB-mounted K50FL. Not actual speaker terminal coordinates.'}[ref]
  pd[ref]['footprint_source']='Manufacturer-dimensional own footprint'
 if ref=='C706':assert any('6.3x5.8' in m.m_Filename for m in f.Models()),'Native 3D model must match low-profile component'
E=S/'engineering';(E/f'Bestueckung_{v}.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');(E/f'Qualifiziertes_Modell_{v}.json').write_text(json.dumps(model,ensure_ascii=False,indent=2)+'\n')
with (E/f'Padzuordnung_{v}.csv').open('w',newline='',encoding='utf-8-sig') as file:
 w=csv.writer(file,delimiter=';');w.writerow(['Ref','Wert','Footprint','Kontaktindex','Physischer_Kontakt','Symbol_Pin','Funktion','KiCad_Netz','Modellnetz','X_mm','Y_mm','Bohrung_mm','Seite']);w.writerows(ledger)
edges=[pt for g in b.GetDrawings() if g.GetLayer()==k.Edge_Cuts for pt in [g.GetStart(),g.GetEnd()]];dims=[(max(p.x for p in edges)-min(p.x for p in edges))/1e6,(max(p.y for p in edges)-min(p.y for p in edges))/1e6,b.GetDesignSettings().GetBoardThickness()/1e6];assert dims[0]<=65 and dims[1]<=130
assert all(i['courtyard'][0]>=0 and i['courtyard'][1]>=0 and i['courtyard'][2]<=65 and i['courtyard'][3]<=130 for i in out),'Native assembly courtyards exceed module XY envelope'
stats={'variant':v,'board_mm':dims,'module_max_mm':[65,130,24],'cover_nominal_depth_mm':23.6,'cover_inside_z_mm':23.0,'pcb_front_z_mm':13.6,'mounts':mounts,'footprints':len(list(b.GetFootprints())),'tracks':sum(not isinstance(t,k.PCB_VIA) for t in b.GetTracks()),'via_types':dict(collections.Counter(int(t.GetViaType()) for t in b.GetTracks() if isinstance(t,k.PCB_VIA))),'highest_rear_component_z':max(14.8+i['height_mm'] for i in out if i['side']=='B'),'source':'native positions and native Edge.Cuts centerline dimensions; component heights are documented limits/design values; prototype measurement pending'}
stats['rear_cover_clearance_nominal']=round(23-stats['highest_rear_component_z'],3);assert stats['highest_rear_component_z']<23
(E/f'PCB_Metriken_{v}.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n');print(v,len(out),'placements',len(ledger),'physical contacts',stats)
