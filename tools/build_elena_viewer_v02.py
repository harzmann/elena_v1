from pathlib import Path
import json,shutil,re,base64
ROOT=Path(__file__).resolve().parents[1];S=ROOT/'hardware/elena_v02/engineering';O=ROOT/'output/elena_v02';old=S/'baseline';D=json.loads((old/'layout_model.json').read_text());Q=json.loads((S/'qualified_model.json').read_text())
D['modules']['I'].update(width=210.2,outer=213.8,case='CNC 210.0',order='65610210',cover='CNC 210.0 F-G / 65622210',drawing='1K 5465.023.02')
for b,m in D['modules'].items():
 pmap={p['ref']:p for sh in Q[b]['sheets'] for p in sh['parts']};pos={p['ref']:p for p in json.loads((S/b/'placement_v02.json').read_text())};m['name']='ELENA '+m['name']
 for p in m['parts']:
  pp=pos[p['ref']];x1,y1,x2,y2=pp['courtyard'];p.update(x=pp['center'][0],y=86.1-pp['center'][1],w=x2-x1-.6,d=y2-y1-.6,value=pmap[p['ref']]['value'],dimension_status='Native KiCad-Landpattern; 3D-Körper vereinfacht, Musterabgleich offen');p['body_box']=[x1+.3,86.1-y2+.3,x2-.3,86.1-y1-.3]
  if b=='I' and p['ref'].startswith('SW'):p.update(value='5 / 12 / 24 V | ein Steckjumper',height=6,style='HEADER')
D['rail_width']=sum(m['outer'] for m in D['modules'].values())+2*D['gap'];D['product']='ELENA';D['expansion']='Elevator Network Assistent'
(O/'Interaktiv/layout_model.js').write_text('window.LAYOUT_MODEL='+json.dumps(D,ensure_ascii=False)+';',encoding='utf-8');assert (O/'Interaktiv/assets/three.min.js').exists(), 'Repo-lokale Three.js-Bibliothek fehlt'
s=(ROOT/'tools/bopla_explosion_viewer.html').read_text(encoding='utf-8');s=s.replace('NOTRUF','ELENA').replace('Notruf |','ELENA |').replace('CNC 175.0','CNC 210.0').replace('Entwurf V01','Entwurf V02').replace('Entwicklung V01','Entwicklung V02').replace('Bestückungsentwurf V01','Bestückungsentwurf V02');s=s.replace('Zentrale · 8 DI / 8 DO · 4G LTE / VoLTE','Elevator Network Assistent · Zentrale · 8 DI / 8 DO · 4G LTE / VoLTE');s=s.replace('Die Hüllmaße kleiner Bauteile sind Platzhalter. Keine Leiterbahnen, kein freigegebenes Padmapping und keine Fertigungsdaten.','Positionen aus dem elektrischen KiCad-Entwurf V02. Die 3D-Körper sind vereinfacht; die Darstellung zeigt keinen Fertigungsfreigabestand.');s=s.replace('Mechanikentwurf, nicht geroutet','Elektrischer Entwicklungsstand V02').replace('Kein freigegebenes Landpattern','Vereinfachter 3D-Körper zum KiCad-Footprint')
s=s.replace("const capLength={Z:206.8,I:170.7,M:99.5}[b]","const capLength={Z:208.55,I:208.55,M:101.6}[b]").replace('-29.2','-20.575').replace('29.2','20.575')
s=s.replace("if(b==='Z'){cut(-60,-7,17,16);cut(-20,-7,11,6)}",'')
s=s.replace("if(b==='M'){cut(-20,-7,7,7,true);cut(20,-7,7,7,true);cut(0,13,11,6)}","if(b==='M'){cut(-20,-7,7,7,true);cut(20,-7,7,7,true)}")
details=(R if 'R' in globals() else ROOT)/'tools/elena_case_detail_v02.js'
s=s.replace('function makeModule(b,s)',details.read_text(encoding='utf-8')+'\nfunction makeModule(b,s)')
a=s.index(' // Simplified terminal-cover windows');z=s.index(' const end=',a);s=s[:a]+" stockTerminalWindows(shell,s,b);\n"+s[z:]
s=s.replace("const a=prism(shell,side,s.outer-3.2,-s.outer/2+1.6,caseMat.clone()),z=prism(shell,side.map(p=>[-p[0],p[1]]).reverse(),s.outer-3.2,-s.outer/2+1.6,caseMat.clone());[a,z].forEach", "let a;if(b==='Z'){const x0=-s.outer/2+1.6,jx=-33.1,xa=jx-9,xb=jx+9;prism(shell,side,xa-x0,x0,caseMat.clone());const cut=side.map(p=>[p[0],p[1]===25?29.4:p[1]]);a=prism(shell,cut,xb-xa,xa,caseMat.clone());prism(shell,side,s.outer/2-1.6-xb,xb,caseMat.clone())}else a=prism(shell,side,s.outer-3.2,-s.outer/2+1.6,caseMat.clone());const z=prism(shell,side.map(p=>[-p[0],p[1]]).reverse(),s.outer-3.2,-s.outer/2+1.6,caseMat.clone());[a,z].forEach")
s=s.replace("const o=box(parts,p.w", "if(b==='Z'&&p.ref==='J100'){meshUSB(parts,40-s.width/2,43.05-87.31,10,meta);continue}if(b==='Z'&&p.ref==='A20'){meshWiz(parts,72-s.width/2,43.05-71.9,10,meta);continue}\n  const o=box(parts,p.w")
s=s.replace("const cover=new THREE.Mesh(new THREE.ExtrudeGeometry(plate,{depth:2,bevelEnabled:false}),lm);", "const capGeom=fineCurvedCap(plate);const cover=new THREE.Mesh(capGeom,lm);")
s=s.replace('new THREE.PlaneGeometry(w,h)','new THREE.PlaneGeometry(w,h,12,12)').replace('new THREE.PlaneGeometry(la[2],la[3],12,12)','new THREE.PlaneGeometry(la[2],la[3],12,12)')
s=s.replace(' moduleGroups[b]={root,base,shell,pcb,lid,parts,s};',' conformPrintedLid(lid);housingRibs(base,shell,s);\n moduleGroups[b]={root,base,shell,pcb,lid,parts,s};')

start=s.index(" textPlane(lid,b==='I'?");end=s.index(" if(b==='M'){for(let x",start)
s=s[:start]+""" const label=b==='I'?'8 DI / 8 DO':b==='Z'?'ZENTRALE':'4G LTE / VoLTE';
 const B=BRANDING[b];
 const tp=(key,str)=>{const a=B[key];caseText(lid,str,a[0],a[1],65.42,a[2],a[3]);};
 tp('title',B.label);tp('copyright','© 2026 Jörg Harzmann');
 const la=B.logo;const logoPlane=new THREE.Mesh(new THREE.PlaneGeometry(la[2],la[3],12,12),new THREE.ShaderMaterial({uniforms:{logoAlpha:{value:brandTexture},ink:{value:new THREE.Color('#0B2545').convertSRGBToLinear()}},vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',fragmentShader:`uniform sampler2D logoAlpha;uniform vec3 ink;varying vec2 vUv;void main(){float a=texture2D(logoAlpha,vUv).a;if(a<0.02)discard;gl_FragColor=vec4(ink,a);\n#include <encodings_fragment>\n}`,transparent:true,side:THREE.DoubleSide,depthWrite:false,toneMapped:false}));logoPlane.position.set(la[0],la[1],65.45);lid.add(logoPlane);
 // Central sockets are native PCB connectors at the lower edge; no panel extension on the lid.
 if(b==='Z'){textPlane(shell,'USB-C',40-s.width/2,-44.3,25.15,15,2);textPlane(shell,'RJ45 / LAN',72-s.width/2,-44.3,25.15,22,2)}
"""+s[end:]
s=s.replace("box(lid,12,7,5,0,13,60.5,silver);box(lid,9,4,.6,0,13,65.3,dark);",'').replace("textPlane(lid,'USB',0,5.5,65.4,13,2.4)",'')
# Local raised cover above central edge jacks requires a cutaway in lower step.
s=s.replace("let intervals=s.parts.filter(p=>p.style==='TERM'", "let intervals=s.parts.filter(p=>(p.style==='TERM'||(b==='Z'&&['J100','A20'].includes(p.ref)))")
# Load embedded customer original before constructing module meshes.
data=base64.b64encode((O/'Logo/ELENA_Logo_Transparent.png').read_bytes()).decode();s=s.replace("'use strict';","'use strict';\nconst BRANDING="+json.dumps(json.loads((O/'Logo/Gehaeuse_Druckpositionen.json').read_text()))+";\nconst brandTexture=new THREE.TextureLoader().load('data:image/png;base64,"+data+"',()=>{if(window.viewer)window.viewer.render()});brandTexture.encoding=THREE.sRGBEncoding;")
s=s.replace("textPlane(lid,'MAIN',-20,3,65.4,16,2.4);textPlane(lid,'AUX',20,3,65.4,16,2.4);","textPlane(lid,'MAIN',-20,1.5,65.4,14,2);textPlane(lid,'AUX',20,1.5,65.4,14,2);")
s=s.replace('function prism(parent', '''function caseText(parent,str,x,y,z,w,h){const c=document.createElement('canvas'),ctx=c.getContext('2d');ctx.font='64px Arial';const tw=ctx.measureText(str).width;c.width=Math.ceil(tw+8);c.height=88;ctx.font='64px Arial';ctx.fillStyle='#0B2545';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(str,c.width/2,44);const tex=new THREE.CanvasTexture(c);tex.encoding=THREE.sRGBEncoding;const plane=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:tex,transparent:true,side:THREE.DoubleSide,depthWrite:false}));plane.position.set(x,y,z);parent.add(plane);return plane;}
function prism(parent''')
s=s.replace('<button data-cam="iso">Isometrie</button>','<button data-cam="iso">Isometrie</button><button id="ports">USB-C / RJ45 Detail</button>')
s=s.replace('window.viewer={setModule', "function connectorView(front=false){setModule('Z');setExplode(0);const m=moduleGroups.Z;const t=new THREE.Vector3(m.root.position.x-49.1,-43,18.3),v=new THREE.Vector3(front?0:-.12,-1,front?.01:.38).normalize().multiplyScalar(180);controls.target.copy(t);camera.position.copy(t).add(v);camera.up.set(0,0,1);const hh=18,ar=view.clientWidth/view.clientHeight;camera.left=-hh*ar;camera.right=hh*ar;camera.top=hh;camera.bottom=-hh;camera.zoom=1;camera.updateProjectionMatrix();controls.update();render()}document.getElementById('ports').onclick=()=>connectorView();window.viewer={connectorView,setModule")
s=s.replace("window.VIEWER_READY=true;render();", "if(params.get('cam')==='ports'||params.get('cam')==='ports-front')connectorView(params.get('cam')==='ports-front');window.VIEWER_READY=true;render();")

s=s.replace("</header>",'<a href="https://harzmann.github.io/elena_v1/sprechstelle/" style="color:#dceeff;margin-left:18px">ELENA Sprechstelle · BoTouch</a></header>')
s=s.replace("</style>",'@media(max-width:850px){header{flex-wrap:wrap}header>a{flex-basis:100%;margin-left:0!important;font-size:13px}}</style>',1)
s=s.replace("m.s.name==='IO Board'","m.s.name==='ELENA IO Board'");(O/'Interaktiv/ELENA_Explosionszeichnung.html').write_text(s,encoding='utf-8')
# Self-contained offline deliverable.
stand=s
for name in ['three.min.js','OrbitControls.js']:
 stand=stand.replace('<script src="assets/'+name+'"></script>','<script>'+(O/'Interaktiv/assets'/name).read_text(encoding='utf-8')+'</script>')
stand=stand.replace('<script src="layout_model.js"></script>','<script>'+(O/'Interaktiv/layout_model.js').read_text(encoding='utf-8')+'</script>');(O/'ELENA_Explosionszeichnung_Interaktiv.html').write_text(stand,encoding='utf-8')
r=(ROOT/'tools/render_bopla_views_v01.cjs').read_text().replace("const stage='C:/Users/harzmann.EH-SYSTEMHAUS/AppData/Local/Temp/notruf-pcb-bopla-v01'","const stage='Z:/Entwicklung/pico_notruf_datenlogger/output/elena_v02'").replace('Interaktiv/Explosionszeichnung_Interaktiv.html','ELENA_Explosionszeichnung_Interaktiv.html').replace('CNC 175.0','CNC 210.0').replace('Notrufsystem','ELENA · Elevator Network Assistent').replace('Zentrale |','ELENA Zentrale |').replace('8 DI / 8 DO |','ELENA 8 DI / 8 DO |').replace('4G LTE / VoLTE |','ELENA 4G LTE / VoLTE |');r=r.replace("const todo=","defs.push(['Zentrale_Anschluesse_Detail','Z','ports',0,0,'ELENA Zentrale | USB-C und RJ45'],['Zentrale_Anschluesse_Frontal','Z','ports-front',0,0,'ELENA Zentrale | frontale Anschlussansicht']);\n const todo=").replace("process.argv.includes('--test')?defs.slice(0,1):","process.argv.includes('--ports')?defs.filter(d=>d[0].includes('Anschluesse')):process.argv.includes('--test')?defs.slice(0,1):")
(ROOT/'tools/render_elena_views_v02.cjs').write_text(r,encoding='utf-8')
print('ELENA viewer ready, rail',D['rail_width'])
