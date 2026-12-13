"""Native-PCB-derived V02 offline assembly and installation views.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,base64,html,sys
R=Path(__file__).resolve().parents[1]; H=R/'hardware/elena_cop_v02'; O=R/'output/elena_cop_v02'; O.mkdir(parents=True,exist_ok=True)
logo=base64.b64encode((R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png').read_bytes()).decode()
template=(R/'tools/cop_viewer_v01.html').read_text(encoding='utf-8-sig')
template=template.replace("holes.slice(0,4)","MODEL.mounts.map(p=>[65-p.center[0],p.center[1],p.drill/2])")
template=template.replace("for(let p of PARTS){", "for(let p of PARTS){if(MODEL.variant==='E'&&['MIC1','D980','D981'].includes(p.ref))continue;")
template=template.replace("else if(p.ref==='J100'){", "else if(p.ref==='J100'){g.rotation.z=(180-p.angle)*Math.PI/180;")
template=template.replace("if(p.ref[0]==='J'", "if(MODEL.variant==='E'&&p.ref==='J30'){for(const q of p.pads)box(g,2,2,.035,p.center[0]-q.x,p.center[1]-q.y,0,0xb99446)}else if(p.ref[0]==='J'")
template=template.replace("cv(32.5,65,23.7)","cv(32.5,65,23.3)").replace("plate(lid,65,130,.6", "plate(lid,64.8,129.8,.6")
template=template.replace("lid.add(cup)}", "lid.add(cup);let shoulder=new THREE.Group();shoulder.position.set(x-32.5,65-y,-2.5);annulus(shoulder,3.9,2.25,.4,0,0x454c52);lid.add(shoulder)}")
js=(R/'tools/cop_installation_v02.js').read_text(encoding='utf-8')
js=js.replace('PCB-Umsetzung und Musterprüfung offen.','PCB-Revision umgesetzt; mechanische Musterprüfung offen.').replace('PCB-Umsetzung und Musterpassung offen','PCB V02 umgesetzt · Musterpassung offen')
js=js.replace('Platinenbaugruppe / Einbauziel; PCB-Audiorevision noch offen','Native Platinenbaugruppe V02 / tatsächliche Bauteilpositionen')
# The component drawing is generated once and shared by installation/explosion.
start=js.index("if(MODEL.variant==='E')for(let r of['J30'")
end=js.index("const spacerGroup=",start)
js=js[:start]+js[end:]
js=js.replace('[[ -28,0],[28,0],[0,28]]','[[-28,0],[28,0],[-2.5,28]]').replace('[[-28,0],[28,0],[0,28]]','[[-28,0],[28,0],[-2.5,28]]')
js=js.replace('cyl(g,1,12,0,0,9.6,0x9caab5)','cyl(g,1,6,0,0,11.8,0xe5e2d5);cyl(g,2,1.5,0,0,15.55,0xe5e2d5)')
js=js.replace('annulus(bg,27,25.2,1.7,.5','annulus(bg,27,25.2,1.2,.5')
js=js.replace('annulus(bg,27,24.25,1.2,2.2','annulus(bg,27,23.9,1.2,1.7')
js=js.replace('Bauziel','PCB V02').replace('Bauziel','PCB V02')
js=js.replace('hintere Außenfläche z = 24 mm','hintere Außenfläche z = 23,6 mm').replace('cv(32.5,65,23.7)','cv(32.5,65,23.3)')
js=js.replace("'Geometric target model; no prototype measurement;", "'Native V02 PCB positions; mechanical design, no prototype measurement;")
js=js.replace('depth:24,panelThickness','depth:23.6,panelThickness').replace('hardwareImplemented:false','hardwareImplemented:true')
js=js.replace('65 × 130 × 24 mm</strong>','65 × 130 × 23,6 mm</strong>').replace('Modul 65 × 130 × 24 mm ab','Modul 65 × 130 × 23,6 mm ab')
js=js.replace("cv(65,95,24),'24 mm'", "cv(65,95,23.6),'23,6 mm'")
(R/'tools/cop_installation_pcb_v02.js').write_text(js,encoding='utf-8')
template=template.replace('/*INSTALLATION*/',js)
for n in ['three.min.js','OrbitControls.js']:
 template=template.replace('<!--'+n+'-->','<script>'+(R/'output/elena_v02/Interaktiv/assets'/n).read_text(encoding='utf-8')+'</script>')
lic=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1\LICENSES\ThreeJS_MIT.txt')
template=template.replace('<!--LICENSE-->','<details><summary>Three.js / OrbitControls · MIT</summary><pre>'+html.escape(lic.read_text(encoding='utf-8'))+'</pre></details>')
for v in (sys.argv[1:] or ['E','XE']):
 parts=json.loads((H/f'engineering/Bestueckung_{v}.json').read_text(encoding='utf-8'))
 metrics=json.loads((H/f'engineering/PCB_Metriken_{v}.json').read_text(encoding='utf-8'))
 model={'variant':v,'name':'ELENA COP-'+v+' V02','reference':'Einbauziel: 2N '+('919640E' if v=='E' else '919640XE'),'mounts':metrics['mounts']}
 content=template.replace('/*MODEL*/','const MODEL='+json.dumps(model,ensure_ascii=False)+';const PARTS='+json.dumps(parts,ensure_ascii=False)+';const LOGO="data:image/png;base64,'+logo+'";')
 (O/f'ELENA_COP_{v}_Interaktiv.html').write_text(content,encoding='utf-8')
print('Created native-derived V02 E/XE viewers')
