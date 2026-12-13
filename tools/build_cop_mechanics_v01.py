"""Own COP mechanical source, printable mounting masters and offline assemblies.
© 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,base64,html
R=Path(__file__).resolve().parents[1];H=R/'hardware/elena_cop_v01';O=R/'output/elena_cop_v01';C=O/'CAD';C.mkdir(parents=True,exist_ok=True)
cfg=json.loads((H/'engineering/Varianten.json').read_text(encoding='utf-8'));logo=base64.b64encode((R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png').read_bytes()).decode();mounts=[[4,4,2.25],[61,4,2.25],[4,126,2.25],[61,126,2.25]]
parts_path=H/'engineering/Bestueckung.json';parts=json.loads(parts_path.read_text(encoding='utf-8')) if parts_path.exists() else [];values={p['ref']:p['value'] for s in json.loads((H/'engineering/Schaltungsmodell.json').read_text(encoding='utf-8'))['sheets'] for p in s['parts']}
for p in parts:p['value']=values.get(p['ref'],'')
geometry={'units':'mm','origin':'links oben, Blick von Kabine auf COP, z nach hinten','outer_mm':[65,130,24],'mounts':mounts,'carrier':{'thickness':1.6,'material':'FR4 / elektrisch isolierend','E_holes':mounts+[[32.5,27.5,23],[32.5,123,1.5],[22.5,113,2.6],[42.5,113,2.6]],'XE_holes':mounts},'pcb':{'width':65,'height':130,'thickness':1.2,'front_z':13.6},'rear_lid':{'thickness':.6,'outer_z':24,'material':'PC / Prototyp druckbares PA12; Werkstoffprüfung erforderlich','attachment':'4 Clipaufnahmen auf runden M4-Distanzmuttern OD7x6; Passung am Muster abstimmen','clip_outer_radius':3.9,'clip_inner_radius':3.4,'clip_bottom_z':20.2,'inside_z':23.4,'logo_box':[5,2,9.385049,12]},'spacer':{'bore':4.5,'od':6.8,'length':12},'fastening':'Vorhandene vierM4-Stehbolzen; nutzbare Länge, Einschraubtiefe und Kollisionsfreiheit am Original prüfen. ELENA-Buchsen benötigen passende neue Gegenstecker.','external_mic_holder':{'size':[25,25,1.6],'hole_dia':3,'adhesive':'umlaufendes geschlossenzelliges Dichtband; Öffnung des COP mindestensØ3'},'external_speaker_holder':{'size':[60,60,1.6],'opening_dia':46,'holes':[[4,4,1.6],[56,4,1.6],[4,56,1.6],[56,56,1.6]],'status':'eigener Halter; kein nachgewiesener Ersatz der unbekannten OEM-Halterbohrungen'},'physical_verification':False}
geometry['carrier']['E_holes'] += [[4.5,27.5,.9],[60.5,27.5,.9],[32.5,55.5,.9]]
geometry['external_speaker_holder']['holes'] += [[2,30,.9],[58,30,.9],[30,58,.9]]
geometry['speaker_clamp']={'outer_dia':54,'lower_inner_dia':50.4,'lip_inner_dia':48.5,'z':[1.6,3.3,4.5],'ears':[[-28,0],[28,0],[0,28]],'screws':'3x M1.6x6 countersunk / nuts; carrier only, no additional COP drilling','status':'prototype sample retention and diaphragm clearance check required'}
geometry['mic_retainer']={'gasket':[9.5,3,.5],'ring':[12,9.9,4],'sound_hole_dia':3,'method':'electronically compatible elastic adhesive; verify retention after cure'}
(H/'engineering/Mechanik.json').write_text(json.dumps(geometry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def master(name,w,h,holes,label=None):
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><g fill="none" stroke="#18354b" stroke-width="0.15"><rect x="0.1" y="0.1" width="{w-.2}" height="{h-.2}"/>']
 entities=[]
 for x,y,r in holes:s.append(f'<circle cx="{x}" cy="{y}" r="{r}"/>');entities+=['0','CIRCLE','8','CUT','10',str(x),'20',str(h-y),'40',str(r)]
 for a,b in [((0,0),(w,0)),((w,0),(w,h)),((w,h),(0,h)),((0,h),(0,0))]:entities+=['0','LINE','8','CUT','10',str(a[0]),'20',str(h-a[1]),'11',str(b[0]),'21',str(h-b[1])]
 s.append('</g>')
 if label:s.append(f'<image x="5" y="2" width="9.385049" height="12" xlink:href="data:image/png;base64,{logo}"/><text x="18" y="10" font-family="Arial" font-size="4" fill="#18354b">{label}</text><text x="5" y="125" font-family="Arial" font-size="1.7">© 2026 Jörg Harzmann</text>')
 s.append('</svg>');(C/(name+'.svg')).write_text(''.join(s),encoding='utf-8');(C/(name+'.dxf')).write_text('\n'.join(['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']+entities+['0','ENDSEC','0','EOF'])+'\n',encoding='ascii')
for v in ['E','XE']:
 master('COP_'+v+'_Fronttraeger_65x130',65,130,geometry['carrier'][v+'_holes']);master('COP_'+v+'_Rueckdeckel_Druck',65,130,[],label='COP-'+v)
 model={'variant':v,'name':'ELENA COP-'+v,'reference':'Einbauziel: 2N '+('919640E' if v=='E' else '919640XE'),'geometry':geometry}
 template=(R/'tools/cop_viewer_v01.html').read_text(encoding='utf-8-sig');template=template.replace('/*MODEL*/','const MODEL='+json.dumps(model,ensure_ascii=False)+';const PARTS='+json.dumps(parts,ensure_ascii=False)+';const LOGO="data:image/png;base64,'+logo+'";')
 # Installation is a separately labelled design target; it does not change the V01 CAD.
 template=template.replace('/*INSTALLATION*/',(R/'tools/cop_installation_v02.js').read_text(encoding='utf-8'))
 for n in ['three.min.js','OrbitControls.js']:template=template.replace('<!--'+n+'-->','<script>'+(R/'output/elena_v02/Interaktiv/assets'/n).read_text(encoding='utf-8')+'</script>')
 lic=R/'LICENSES/ThreeJS_MIT.txt'
 if not lic.exists():lic=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1\LICENSES/ThreeJS_MIT.txt')
 template=template.replace('<!--LICENSE-->','<details><summary>Three.js / OrbitControls · MIT</summary><pre style="white-space:pre-wrap;font-size:10px">'+html.escape(lic.read_text(encoding='utf-8'))+'</pre></details>')
 (O/('ELENA_COP_'+v+'_Interaktiv.html')).write_text(template,encoding='utf-8')
master('COP_XE_Mikrofonhalter_25x25',25,25,[[12.5,12.5,1.5]])
master('COP_XE_Lautsprecherhalter_60x60',60,60,geometry['external_speaker_holder']['holes']+[[30,30,23]])
master('COP_Bohrschablone_1zu1',65,130,mounts+[[32.5,27.5,22.5],[32.5,123,1.5],[22.5,113,2.6],[42.5,113,2.6]])
print('Created own COP mechanics and two offline viewers; placement count',len(parts))
