"""Actual V02 holes/vias and component list; run per variant in KiCad container.
©2026 Jörg Harzmann, ELENA-NC-1.0.
"""
from pathlib import Path
import json,csv,sys,collections
import pcbnew as k
S=Path('/work/COP2');v=sys.argv[1];b=k.LoadBoard(str(S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb'));O=S/f'Fertigung/{v}';O.mkdir(parents=True,exist_ok=True)
rows=[]
for t in b.GetTracks():
 if not isinstance(t,k.PCB_VIA):continue
 a,z=t.TopLayer(),t.BottomLayer();typ=int(t.GetViaType());rows.append([t.m_Uuid.AsString(),'',t.GetPosition().x/1e6,t.GetPosition().y/1e6,t.GetDrill()/1e6,k.LayerName(a),k.LayerName(z),t.GetNetname(),'Laser-Microvia kupfergefuellt' if typ==k.VIATYPE_MICROVIA else 'PCB-Via harzgefuellt kupferueberkappt IPC4761-VII'])
for f in b.GetFootprints():
 for p in f.Pads():
  d=p.GetDrillSize().x/1e6
  if not d:continue
  kind='NPTH nicht fuellen' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else 'PCB-VIP harzgefuellt kupferueberkappt IPC4761-VII' if d<=.3 else 'Echte Anschlussbohrung NICHT fuellen'
  rows.append([p.m_Uuid.AsString(),f.GetReference()+'.'+p.GetNumber(),p.GetPosition().x/1e6,p.GetPosition().y/1e6,d,'F.Cu','B.Cu',p.GetNetname(),kind])
with (O/f'ELENA_COP_{v}_Bohrungen_Via_Prozess.csv').open('w',newline='',encoding='utf-8-sig') as file:
 w=csv.writer(file,delimiter=';');w.writerow(['UUID','Kontakt','X_mm','Y_mm','Bohrung_mm','Von','Bis','Netz','Fertigungsprozess']);w.writerows(rows)
m=json.loads((S/f'engineering/Qualifiziertes_Modell_{v}.json').read_text());bom=[]
for s in m['sheets']:
 for p in s['parts']:
  if p['ref']=='TP1' or v=='E' and p['ref']=='J30':continue
  bom.append([p['ref'],p['value'],p.get('footprint',''),p.get('mpn',''),p.get('manufacturer',''),'PCB-Korb / feste AWG26-Loetleitungen' if v=='E' and p['ref']=='LS1' else 'extern' if p.get('off_board') else 'PCB'])
with (O/f'ELENA_COP_{v}_BOM.csv').open('w',newline='',encoding='utf-8-sig') as file:
 w=csv.writer(file,delimiter=';');w.writerow(['Ref','Wert','Footprint','MPN','Hersteller','Montage']);w.writerows(bom)
raw=O/f'ELENA_COP_{v}_Positionen_Roh.csv'
if raw.exists():
 with raw.open(newline='') as file:r=list(csv.reader(file))
 with (O/f'ELENA_COP_{v}_Positionen_Bestueckung.csv').open('w',newline='') as file:csv.writer(file).writerows([r[0]]+[x for x in r[1:] if x[0] not in ['TP1'] and not(v=='E' and x[0]=='J30')])
(O/'Fertigungspruefung.json').write_text(json.dumps({'variant':v,'hole_items':len(rows),'classifications':dict(collections.Counter(r[-1] for r in rows)),'coordinate_system':'native KiCad mm; unmirrored XY; bottom-side orientation from native placement file','qualification':'CAM/HDI fabricator acceptance and prototype required'},indent=2)+'\n');print(v,len(rows),'actual hole/via records')
