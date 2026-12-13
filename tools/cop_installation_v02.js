/* ELENA interactive installation design. Copyright 2026 Jörg Harzmann.
 * LicenseRef-ELENA-NC-1.0; Three.js retains its MIT licence.
 * Coordinates: x right / y down, as seen from the cabin; z into the shaft.
 * This target model is deliberately separate from the released V01 PCB model.
 */
{
// Keep shallow front-face decals stable when framing both distant assemblies.
camera.near=1;camera.updateProjectionMatrix();
const css=document.createElement('style');css.textContent=`
aside{width:335px}#drawing-modes{display:flex;gap:4px;margin:12px 0}
#drawing-modes{position:sticky;top:0;z-index:3;background:white;padding:6px 0}
#drawing-modes button{flex:1;margin:0;font-weight:bold}
button[aria-pressed=true]{background:#153f58;color:white;border-color:#153f58}
#installation-controls label{display:block;margin:10px 0 4px;line-height:1.4}
#installation-controls select{width:100%;padding:8px;color:#10273d;border:1px solid #bcc9d3;border-radius:5px;background:white}
#installation-controls .row{display:flex;gap:5px;align-items:center}
#installation-controls .row button{flex:1;min-width:0;font-size:12px;padding:8px 4px;margin:3px 0}#installation-controls output{font-weight:bold}
#install-step-note,#install-gap{line-height:1.5;padding:10px;border-radius:6px;background:#edf4fa}
#install-gap[data-ok=false]{background:#fff0d9;color:#754500}
#install-help{font-size:12px;line-height:1.5}#drawing-note{font-size:12px;padding:8px;background:#fff2db;line-height:1.5}
#install-measures{width:100%;border-collapse:collapse;font-size:12px;margin:10px 0}
#install-measures td{padding:5px 2px;border-bottom:1px solid #dfe6ea;vertical-align:top}
#installation-controls [hidden]{display:none}#caption{max-width:calc(100% - 50px)}
#sub{max-width:calc(100% - 40px);padding:4px;background:#edf2f6d9}
@media(max-width:650px){aside{width:100%;height:43vh}main{height:57vh}#caption{font-size:16px!important;max-width:calc(100% - 24px)}#sub{font-size:10px;bottom:5px}#drawing-modes{margin:8px 0}}
`;document.head.append(css);
const side=document.querySelector('aside'),status=document.querySelector('#status');
const tabs=document.createElement('nav');tabs.id='drawing-modes';tabs.setAttribute('aria-label','Zeichnungsmodus');
tabs.innerHTML='<button id="mode-explosion" aria-pressed="true">Explosion</button><button id="mode-installation" aria-pressed="false">Einbau</button>';status.after(tabs);
const explodeControls=document.createElement('section');explodeControls.id='explosion-controls';tabs.after(explodeControls);
for(const el of [document.querySelector('label[for=explode]'),document.querySelector('#explode'),document.querySelector('#assembled').parentElement])explodeControls.append(el);
const ui=document.createElement('section');ui.id='installation-controls';ui.hidden=true;
ui.innerHTML=`<p id="drawing-note"><strong>Gemeinsamer Modulaufbau V02</strong><br>${MODEL.variant==='E'?'Lautsprecher, Mikrofon und bestückte LEDs als gemeinsame Platinenbaugruppe; kein separater Frontträger.':'Hauptmodul mit abgesetzter Akustik. Position der externen Audioteile nur beispielhaft.'} Explosion und Einbau verwenden dieselben Bauteile. Die zugehörige PCB-Revision und Musterpassung stehen noch aus.</p>
<label for="install-step">Montageschritt</label><select id="install-step">
<option value="1">1 · Tableau und M4-Stehbolzen</option><option value="2">2 · Lichtleiter und Dichtflächen</option>
<option value="3">3 · Platinenbaugruppe montieren</option><option value="4">4 · SPE, Notruftaster und Notlicht</option><option value="5" selected>5 · Rückseitiger Berührungsschutz</option></select>
<div class="row"><button id="install-prev" aria-label="Vorheriger Montageschritt">Zurück</button><button id="install-next" aria-label="Nächster Montageschritt">Weiter</button></div>
<p id="install-step-note" aria-live="polite"></p>
<label for="install-thickness">Tableaustärke: <output id="install-thickness-value">2,0 mm</output></label>
<input id="install-thickness" type="range" min="1.2" max="2.4" step="0.1" value="2.0">
<label><input id="install-leds" type="checkbox" checked> LED-Anzeigen über Lichtleiter verwenden</label>
<label><input id="install-panel-transparent" type="checkbox" checked> Tableau transparent</label>
<label><input id="install-cut" type="checkbox"> Rechte Tableauhälfte ausblenden</label>
<label><input id="install-dimensions" type="checkbox" checked> Einbaumaße einblenden</label>
<label><input id="install-remote" type="checkbox" checked> Abgesetztes Bedienfeld anzeigen</label>
<label><input id="install-light-on" type="checkbox" checked> Notlicht leuchtet (Darstellung)</label>
<p id="install-gap" aria-live="polite"></p>
<div class="row"><button id="install-front">Tableau von vorn</button><button id="install-side">Einbau von der Seite</button></div>
<div class="row"><button id="install-overview">Gesamtansicht</button><button id="install-module">Sprechstelle</button><button id="install-controls">Bedienfeld</button></div>
<details><summary>Maße, Einbaudetails und Quellen</summary><table id="install-measures"><tr><td>Bezugsfläche</td><td>Tableau innen z = 0; links oben am 65 × 130-mm-Modul x/y = 0</td></tr>
<tr><td>Montage</td><td>4 × M4; Raster 57 × 122 mm; Zentren (4/4), (61/4), (4/126), (61/126)</td></tr>
<tr><td>Bauraum</td><td>24 mm hinter der Tableau-Innenfläche; Kabelabgang zusätzlich</td></tr>
<tr><td>PCB-Zielposition</td><td>Vorderseite z = 13,6 mm; Dicke 1,2 mm</td></tr>
<tr><td>Bedienfeld</td><td>Notruftaster und separate 12-V-Notbeleuchtung abgesetzt bei Etagen- und Türtastern. Anordnung und Größen beispielhaft; am Kunden-Tableau abstimmen.</td></tr>
${MODEL.variant==='E'?'<tr><td>Lautsprecher</td><td>(32,5/28) mm; perforierte Fläche Ø40 mm; umlaufend abdichten</td></tr><tr><td>Mikrofon</td><td>(32,5/123) mm; Schallöffnung Ø2 mm als Entwurfswert; dichter Schallkanal</td></tr><tr><td>Lichtleiter</td><td>(22,5/113) und (42,5/113) mm; 20 mm Abstand</td></tr>':'<tr><td>Externe Akustik</td><td>Separate Halter; Positionen und Kabelwege an das reale Tableau anpassen</td></tr>'}
<tr><td>Lichtleiterentwurf</td><td>Bivar PLP5-2-250, Körperlänge 6,4 mm. Pressbohrung nach Hersteller: 0.152″ +0/−0.004″ (3,861 +0/−0,102 mm).</td></tr></table>
<p id="install-help">Öffnungen und Stehbolzen werden vom Aufzughersteller ausgeführt. Bei ungenutzten bestückten LEDs entfallen Lichtleiter und deren Öffnungen. Maßbild aus dem bereitgestellten Kurz-Handbuch, Blatt „Montagezeichnung des Grundmodells Lift1“; die dortigen 3 mm bezeichnen die Mikrofonlage zur unteren Schraubenlinie. V01 verwendet einen abweichenden älteren Einbauentwurf. <a href="https://www.bivar.com/parts_content/Datasheets/PLP5-2-XXX.pdf" target="_blank" rel="noopener">Lichtleiter-Datenblatt</a>. Kein Fertigungsfreigabestand.</p></details>`;explodeControls.after(ui);
const installation=new THREE.Group();installation.name='ELENA installation target V02';scene.add(installation);installation.visible=false;
const commonNote=document.createElement('p');commonNote.id='common-model-note';commonNote.innerHTML='<strong>Modul V02: 65 × 130 × 24 mm</strong><br>Breite × Höhe × Bautiefe; ab Tableau-Innenfläche. Gemeinsames Modell für Explosion und Einbau. PCB-Umsetzung und Musterprüfung offen.';commonNote.style.cssText='font-size:12px;line-height:1.5';explodeControls.prepend(commonNote);
const envelopeUi=document.createElement('p');envelopeUi.innerHTML='<label><input id="install-envelope" type="checkbox"> Modulbauraum 65 × 130 × 24 mm</label>';document.querySelector('#views').before(envelopeUi);
const legacyPickables=[...pickables];
const dims=new THREE.Group();installation.add(dims);const installPickables=[];
const installState={mode:'explosion',step:5,panelThickness:2,leds:true,panelTransparent:true,cutaway:false,dimensions:true,remote:true,notlichtOn:true,focus:'all',envelope:false};
const components={},installInfo=[];let panelGroup;
function item(id,name,kind,position=[0,0,0]){const g=new THREE.Group();g.position.set(...position);g.userData={id,name,kind};installation.add(g);components[id]=g;installInfo.push({id,name,kind});return g;}
function selectable(g){g.traverse(o=>{if(o.isMesh){o.userData.group=g;installPickables.push(o);}});}
function cyl(g,r,h,x,y,z,color){return disc(g,r,h,x,y,z,color);}
function line(g,points,color=0x235c80,dash=false){const ge=new THREE.BufferGeometry().setFromPoints(points.map(p=>new THREE.Vector3(...p)));const ma=dash?new THREE.LineDashedMaterial({color,dashSize:1.3,gapSize:1}):new THREE.LineBasicMaterial({color});const l=new THREE.Line(ge,ma);if(dash)l.computeLineDistances();g.add(l);return l;}
function text(g,string,xyz,w=35,h=5){let c=document.createElement('canvas'),t=c.getContext('2d');t.font='bold 72px Arial';c.width=Math.ceil(t.measureText(string).width)+40;c.height=128;t=c.getContext('2d');t.fillStyle='rgba(237,242,246,.94)';t.fillRect(0,0,c.width,128);t.fillStyle='#153f58';t.font='bold 72px Arial';t.textAlign='center';t.textBaseline='middle';t.fillText(string,c.width/2,66);let sp=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(c),depthTest:false}));sp.scale.set(Math.min(w,c.width/128*h),h,1);sp.position.set(...xyz);g.add(sp);return sp;}
function dimension(a,b,labelText,offset=[0,0,0],width=32){const aa=a.map((v,i)=>v+offset[i]),bb=b.map((v,i)=>v+offset[i]);line(dims,[a,aa,bb,b]);const dir=new THREE.Vector3(...bb).sub(new THREE.Vector3(...aa)).normalize();for(const [p,sgn]of[[aa,1],[bb,-1]]){let cross=new THREE.Vector3(-dir.y,dir.x,0);if(cross.length()<.1)cross.set(0,1,0);cross.normalize().multiplyScalar(1.2);let tip=new THREE.Vector3(...p),end=tip.clone().addScaledVector(dir,sgn*2);line(dims,[end.clone().add(cross).toArray(),p,end.clone().sub(cross).toArray()]);}text(dims,labelText,aa.map((v,i)=>(v+bb[i])/2+(i===1?3:0)),width);}
function disposeTree(group){group.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material){for(const m of(Array.isArray(o.material)?o.material:[o.material])){if(m.map)m.map.dispose();m.dispose();}}});}
function cloneAssembly(original){ // Picking metadata contains object references, not serializable model data.
 const records=[];original.traverse(o=>{records.push([o,o.userData]);o.userData={};});
 try{return original.clone(true);}finally{for(const[o,data]of records)o.userData=data;}
}
function buildPanel(){if(panelGroup){installation.remove(panelGroup);disposeTree(panelGroup);for(let i=installPickables.length-1;i>=0;i--)if(installPickables[i].userData.group===panelGroup)installPickables.splice(i,1);}
 const isE=MODEL.variant==='E',left=isE?-20:-75,top=-20,w=isE?105:240,h=170;
 panelGroup=new THREE.Group();panelGroup.userData={id:'COP',name:'Kunden-Tableau / Öffnungen und Stehbolzen vom Aufzughersteller'};installation.add(panelGroup);
 const centers=isE?[[32.5,28,20],[32.5,123,1]]:[[-38,27.5,20],[112,111,1]];
 const hs=[];for(let [x,y,r]of centers){if(r>2){for(let dx=-18;dx<=18;dx+=3)for(let dy=-18;dy<=18;dy+=3)if(Math.hypot(dx,dy)+.7<r)hs.push([x+dx-left,y+dy-top,.7]);}else hs.push([x-left,y-top,r]);}
 if(installState.leds)for(let [x,y]of(isE?[[22.5,113],[42.5,113]]:[[104,75],[124,75]]))hs.push([x-left,y-top,1.9304]);
 if(installState.cutaway){ // Half-panel with only holes strictly inside it.
  const cutX=32.5,ww=cutX-left;panelGroup.position.set(...cv(left+ww/2,top+h/2,-installState.panelThickness/2));
  plate(panelGroup,ww,h,installState.panelThickness,hs.filter(([x,y,r])=>x+r<ww).map(([x,y,r])=>[ww-x,y,r]),0xaeb9c1);
 }else{panelGroup.position.set(...cv(left+w/2,top+h/2,-installState.panelThickness/2));plate(panelGroup,w,h,installState.panelThickness,hs.map(([x,y,r])=>[w-x,y,r]),0xaeb9c1);}
 panelGroup.traverse(o=>{if(o.isMesh){o.material.transparent=installState.panelTransparent;o.material.opacity=installState.panelTransparent?.24:1;o.material.side=THREE.DoubleSide;o.material.depthWrite=!installState.panelTransparent;}});selectable(panelGroup);
}
// Current PCB component placement is only a context model for the installation target.
const board=item('PCB-V02','Platinenbaugruppe / Einbauziel; PCB-Audiorevision noch offen','board');
const cloned=cloneAssembly(pcb);cloned.position.set(...cv(32.5,65,14.2));board.add(cloned);
if(MODEL.variant==='E')for(let r of['J30','J700','J900','J910']){const i=PARTS.findIndex(p=>p.ref===r);if(i>=0&&cloned.children[i+1])cloned.children[i+1].visible=false;}
const spacerGroup=item('DIST','Vier isolierende M4-Distanzen / 13,6 mm ab Tableau-Innenfläche','board');
for(const[x,y]of[[4,4],[61,4],[4,126],[61,126]]){let p=cv(x,y,0);let g=new THREE.Group();g.position.set(...p);annulus(g,3.4,2.25,13.6,0,0xe5e2d5);cyl(g,3.5,6,0,0,17.8,0xa9b3bb);spacerGroup.add(g);}
const studs=item('M4','Kundenseitige M4-Stehbolzen / nutzbare Länge am Original abstimmen','panel');
for(const[x,y]of[[4,4],[61,4],[4,126],[61,126]]){let p=cv(x,y,11.1);cyl(studs,2,22.2,...p,0x82919c);}
let audio=item('AUDIO',MODEL.variant==='E'?'Auf der Platinenbaugruppe befestigte Akustik / Bauziel':'Abgesetzte Akustik / Montagepositionen beispielhaft','board');
const microphoneGroup=item('MIC-PCB',MODEL.variant==='E'?'Direkt bestücktes Mikrofon mit abgedichtetem Schallkanal / Bauziel':'Abgesetztes Mikrofon mit abgedichtetem Halter / Einbaubeispiel','board');
function audioSpeaker(x,y,withPosts){const sg=new THREE.Group();sg.position.set(...cv(x,y,1));audio.add(sg);cyl(sg,25,1.2,0,0,.6,0xa9b3bb);cyl(sg,22,3.7,0,0,3.05,0x272b30);cyl(sg,10.5,3.2,0,0,6.5,0xa9b3bb);cyl(sg,21.8,.15,0,0,-.1,0x252a30);
 const bg=new THREE.Group();bg.position.set(...cv(x,y,.5));audio.add(bg);annulus(bg,27,23,.5,0,0x323d46);annulus(bg,27,25.2,1.7,.5,0x58656e);annulus(bg,27,24.25,1.2,2.2,0x58656e);
 const gasket=new THREE.Group();gasket.position.set(...cv(x,y,0));audio.add(gasket);annulus(gasket,25,23,.5,0,0x202c35);
 if(withPosts)for(const[dx,dy]of[[-28,0],[28,0],[0,28]]){const g=new THREE.Group();g.position.set(...cv(x+dx,y+dy,0));annulus(g,2,1.1,10.2,3.4,0x58656e);cyl(g,1,12,0,0,9.6,0x9caab5);audio.add(g);line(audio,[cv(x+Math.sign(dx)*25,y+Math.sign(dy)*25,3.4),cv(x+dx,y+dy,3.4)],0x58656e);}
}
function audioMic(x,y,onPCB){const z=onPCB?8.95:2.1;const g=new THREE.Group();g.position.set(...cv(x,y,z));microphoneGroup.add(g);cyl(g,4.85,4.65,0,0,2.325,0xa9b3bb);cyl(g,3.4,.15,0,0,-.1,0x1d252c);const duct=new THREE.Group();duct.position.set(...cv(x,y,0));microphoneGroup.add(duct);annulus(duct,4.85,1,z,0,0x303a42);}
if(MODEL.variant==='E'){audioSpeaker(32.5,28,true);audioMic(32.5,123,true);}else{audioSpeaker(-38,27.5,false);audioMic(112,111,false);}
const leds=item('LED-PCB',MODEL.variant==='E'?'Gelbe und grüne LED auf PCB bestückt / Lichtleiter zur Front':'Gelbe und grüne LED abgesetzt bestückt / Lichtleiter zur Front','board');
const guideGroup=item('LICHT','Zwei frontseitig eingepresste Lichtleiter / Bivar PLP5-2-250 Entwurf','light');
function buildGuides(){for(let i=installPickables.length-1;i>=0;i--)if(installPickables[i].userData.group===guideGroup)installPickables.splice(i,1);while(guideGroup.children.length){let c=guideGroup.children.pop();c.parent=null;disposeTree(c);}for(const[x,y,col]of(MODEL.variant==='E'?[[22.5,113,0xf3bd25],[42.5,113,0x36ba6c]]:[[104,75,0xf3bd25],[124,75,0x36ba6c]])){
 const g=new THREE.Group();g.position.set(...cv(x,y,-installState.panelThickness));guideGroup.add(g);let a=cyl(g,1.9558,6.4,0,0,3.2,col);a.material.transparent=true;a.material.opacity=.7;cyl(g,3.3,.3,0,0,-.15,0xd1dde4);cyl(g,2.5,1.3,0,0,-.65,col);
}selectable(guideGroup);}
for(const[x,y,col]of(MODEL.variant==='E'?[[22.5,113,0xf3bd25],[42.5,113,0x36ba6c]]:[[104,75,0xf3bd25],[124,75,0x36ba6c]])){let g=new THREE.Group();g.position.set(...cv(x,y,9.3));leds.add(g);cyl(g,2.5,8.6,0,0,0,col);cyl(g,2.95,1,0,0,3.8,col);for(let dx of[-1.27,1.27])cyl(g,.25,2,dx,0,5.3,0xa9b3bb);}
const wiring=item('KABEL','Anschlussbeispiele / Kabelwege und Freiraum am realen Tableau abstimmen','wiring');
function wire(a,b,color){let av=new THREE.Vector3(...cv(...a)),bv=new THREE.Vector3(...cv(...b)),mid=av.clone().add(bv).multiplyScalar(.5);mid.z+=7;let c=new THREE.QuadraticBezierCurve3(av,mid,bv);let mesh=new THREE.Mesh(new THREE.TubeGeometry(c,24,.45,8,false),mat(color));wiring.add(mesh);}
for(const[off,col]of[[0,0x275f91],[1.5,0xadc2d2]])wire([12+off,8,19],[12+off,-12,28],col);
if(MODEL.variant==='XE')for(const[a,b]of[[[27.1,108.6,10],[-38,27.5,9]],[[34.4,116,10],[112,111,6]],[[14,100,10],[104,75,14]],[[14,115,10],[124,75,14]]])wire(a,b,0x405e6d);
// Existing cabin controls are installation context, not an ELENA floor/door controller.
// Positions are an illustrative arrangement derived from the customer's photograph.
const remoteLayout={left:MODEL.variant==='E'?130:210,top:-20,width:90,height:282};
const remoteX=remoteLayout.left+45,lampY=0,alarmX=remoteLayout.left+66,alarmY=229;
const remotePanel=item('BEDIENFELD','Vorhandenes Bedienfeld / Positionen und Abmessungen beispielhaft','remote-panel');
const floorControls=item('ETAGEN-TUER','Etagen 6 bis 1 und Tür auf/zu / Anschlüsse an vorhandener Aufzugsteuerung','remote-context');
const remoteAlarm=item('NOTRUF','Abgesetzter Notruftaster / potentialfreier Kontakt an J750: 1 GND, 2 ALARM1; NO/NC im Profil festlegen','remote-device');
const remoteLamp=item('NOTLICHT','Abgesetzte Notbeleuchtung / J850: 1 LIGHT_12V, 2 GND; vorläufig 12 V / max. 3 W; zentrale Versorgung über SPE','remote-device');
const alarmCable=item('NOTRUF-KABEL','Kontaktleitung Notruftaster zu J750 / potentialfrei, zwei Adern','remote-wire');
const lightCable=item('NOTLICHT-KABEL','Versorgungsleitung Notbeleuchtung zu J850/1–2 / 12 V; getrennt vom Notrufkontakt','remote-wire');
function roundedRect(w,h,r){const s=new THREE.Shape(),a=-w/2,b=-h/2;s.moveTo(a+r,b);s.lineTo(a+w-r,b);s.quadraticCurveTo(a+w,b,a+w,b+r);s.lineTo(a+w,b+h-r);s.quadraticCurveTo(a+w,b+h,a+w-r,b+h);s.lineTo(a+r,b+h);s.quadraticCurveTo(a,b+h,a,b+h-r);s.lineTo(a,b+r);s.quadraticCurveTo(a,b,a+r,b);return s;}
function roundBody(group,w,h,r,t,x,y,z,color){const sh=roundedRect(w,h,r),m=new THREE.Mesh(new THREE.ExtrudeGeometry(sh,{depth:t,bevelEnabled:false,curveSegments:12}),mat(color));m.position.set(...cv(x,y,z));group.add(m);return m;}
function controlGraphic(group,x,y,z,type){const c=document.createElement('canvas');c.width=c.height=256;const t=c.getContext('2d');t.clearRect(0,0,256,256);t.strokeStyle=type==='alarm'?'#ffcd32':'#1f2c36';t.fillStyle=t.strokeStyle;t.lineWidth=13;t.lineJoin='round';t.lineCap='round';
 if(type==='alarm'){t.beginPath();t.moveTo(58,181);t.lineTo(72,159);t.lineTo(77,106);t.bezierCurveTo(78,47,178,47,179,106);t.lineTo(184,159);t.lineTo(198,181);t.closePath();t.stroke();t.beginPath();t.arc(128,194,15,0,Math.PI);t.stroke();t.beginPath();t.moveTo(128,47);t.lineTo(128,38);t.stroke();}
 else if(type==='open'||type==='close'){t.beginPath();t.moveTo(128,55);t.lineTo(128,201);t.stroke();for(const sign of[-1,1]){const direction=type==='open'?sign:-sign,center=128+sign*62;t.beginPath();t.moveTo(center-direction*18,84);t.lineTo(center+direction*18,128);t.lineTo(center-direction*18,172);t.stroke();}}
 else{t.font='150px Arial';t.textAlign='center';t.textBaseline='middle';t.fillText(type,128,140);}
 const material=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(c),transparent:true,side:THREE.DoubleSide,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2}),face=new THREE.Mesh(new THREE.PlaneGeometry(17,17),material);face.position.set(...cv(x,y,z));face.rotation.y=Math.PI;group.add(face);return face;}
function controlButton(group,x,y,symbol){const base=-installState.panelThickness;
 roundBody(group,24,24,3,1.8,x,y,base-1.8,symbol==='alarm'?0xddaa25:0x27343e);
 roundBody(group,20.5,20.5,2.4,.7,x,y,base-2.5,0xb9c2c7);controlGraphic(group,x,y,base-2.55,symbol);
 roundBody(group,18,18,2,11,x,y,0,0x394751);for(let dx of[-3,3])box(group,1.5,4,4,...cv(x+dx,y,12),0xa9b3bb);
}
function clearRemoteGeometry(group){for(let i=installPickables.length-1;i>=0;i--)if(installPickables[i].userData.group===group)installPickables.splice(i,1);while(group.children.length){const c=group.children.pop();c.parent=null;disposeTree(c);}}
let lampDiffuser;
function buildRemoteControls(){for(const g of[remotePanel,floorControls,remoteAlarm,remoteLamp])clearRemoteGeometry(g);
 const r=remoteLayout,shape=roundedRect(r.width,r.height,2);
 const cutouts=[];for(let floor=6;floor>=1;floor--)cutouts.push([remoteX,37+(6-floor)*26,20,20,2]);
 cutouts.push([r.left+24,199,20,20,2],[r.left+66,199,20,20,2],[alarmX,alarmY,20,20,2],[remoteX,lampY,60,11,2]);
 for(const[x,y,w,h,rad]of cutouts){const hole=roundedRect(w,h,rad),dx=r.left+r.width/2-x,dy=r.top+r.height/2-y,path=new THREE.Path(hole.getPoints(32).map(p=>new THREE.Vector2(p.x+dx,p.y+dy)));shape.holes.push(path);}
 const shell=new THREE.Mesh(new THREE.ExtrudeGeometry(shape,{depth:installState.panelThickness,bevelEnabled:false,curveSegments:12}),mat(0xaeb9c1));shell.position.set(...cv(r.left+r.width/2,r.top+r.height/2,-installState.panelThickness));shell.material.transparent=installState.panelTransparent;shell.material.opacity=installState.panelTransparent?.42:1;shell.material.depthWrite=!installState.panelTransparent;remotePanel.add(shell);
 text(remotePanel,'Vorhandenes Bedienfeld',cv(remoteX,r.top-10,-3),85,6);text(remotePanel,'Einbaubeispiel',cv(remoteX,r.top-2,-3),55,5);
 for(let floor=6;floor>=1;floor--)controlButton(floorControls,remoteX,37+(6-floor)*26,String(floor));
 controlButton(floorControls,r.left+24,199,'close');controlButton(floorControls,r.left+66,199,'open');controlButton(remoteAlarm,alarmX,alarmY,'alarm');
 text(remoteAlarm,'Notruf · J750',cv(alarmX,248,-3),45,5);
 const front=-installState.panelThickness;
 roundBody(remoteLamp,67,17,3,1.2,remoteX,lampY,front-1.2,0x384650);
 lampDiffuser=roundBody(remoteLamp,60,11,2,.8,remoteX,lampY,front-2,0xfff0c3);lampDiffuser.material.emissive=new THREE.Color(0xffedb5);lampDiffuser.material.emissiveIntensity=.6;
 roundBody(remoteLamp,59,10,2,8,remoteX,lampY,0,0x3c4952);
 text(remoteLamp,'Notbeleuchtung · 12 V',cv(remoteX,lampY-12,-3),70,5);
 for(const g of[remotePanel,floorControls,remoteAlarm,remoteLamp])selectable(g);
}
function remoteWire(group,points,color){const curve=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...cv(...p))));group.add(new THREE.Mesh(new THREE.TubeGeometry(curve,64,.55,8,false),mat(color)));}
for(const[off,color]of[[0,0xd4ad2a],[1.8,0x3b4148]])remoteWire(alarmCable,[[65,43+off,20],[78,43+off,26],[remoteLayout.left-14,214+off,28],[alarmX+off-1,alarmY,12]],color);
for(const[off,color]of[[0,0xb84d3e],[1.8,0x3b4148]])remoteWire(lightCable,[[65,88+off,20],[83,88+off,29],[remoteLayout.left-6,lampY+12+off,28],[remoteX+off-1,lampY,8]],color);
text(alarmCable,'J750 · Notrufkontakt',cv(remoteLayout.left-18,173,29),68,5);
text(lightCable,'J850/1–2 · Notlicht',cv(remoteLayout.left-20,61,30),65,5);
const back=item('DECKEL','Rückseitiger Berührungsschutz / hintere Außenfläche z = 24 mm','cover');const backClone=cloneAssembly(lid);backClone.position.set(...cv(32.5,65,23.7));back.add(backClone);
const envelopeMesh=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(65,130,24)),new THREE.LineBasicMaterial({color:0xc57920,transparent:true,opacity:.85}));envelopeMesh.position.set(...cv(32.5,65,12));envelopeMesh.userData.kind='envelope';installation.add(envelopeMesh);envelopeMesh.visible=false;
const moduleParts=['PCB-V02','DIST','AUDIO','MIC-PCB','LED-PCB','DECKEL'];
const explodeOffsets={'PCB-V02':[0,0,0],DIST:[0,0,-10],AUDIO:[0,0,-38],'MIC-PCB':[0,0,-28],'LED-PCB':[0,0,-20],LICHT:[0,0,-60],DECKEL:[0,0,64]};
function moduleBounds(){installation.updateMatrixWorld(true);const bb=new THREE.Box3(),ids=MODEL.variant==='E'?moduleParts:['PCB-V02','DIST','DECKEL'];for(const id of ids){const root=components[id],undo=new THREE.Matrix4().makeTranslation(-root.position.x,-root.position.y,-root.position.z);root.traverse(o=>{if(!o.isMesh||o.geometry.type==='PlaneGeometry')return;let p=o;while(p!==root){if(!p.visible)return;p=p.parent;}if(!o.geometry.boundingBox)o.geometry.computeBoundingBox();const matrix=new THREE.Matrix4().multiplyMatrices(undo,o.matrixWorld);bb.union(o.geometry.boundingBox.clone().applyMatrix4(matrix));});}
 const size=bb.getSize(new THREE.Vector3()).toArray(),min=[32.5-bb.max.x,65-bb.max.y,bb.min.z],max=[32.5-bb.min.x,65-bb.min.y,bb.max.z],target=[65,130,24];return{units:'mm',size:size.map(v=>+v.toFixed(5)),min:min.map(v=>+v.toFixed(5)),max:max.map(v=>+v.toFixed(5)),target,withinEnvelope:min.every(v=>v>=-0.0001)&&max.every((v,i)=>v<=target[i]+0.0001),source:'Geometric target model; no prototype measurement; external controls, light pipes, cables, print graphics and XE audio excluded'};
}
const dimensionBaseZ=-2.2;
dimension(cv(4,4,dimensionBaseZ),cv(61,4,dimensionBaseZ),'57 mm',[0,14,0]);
dimension(cv(4,4,dimensionBaseZ),cv(4,126,dimensionBaseZ),'122 mm',[15,0,0],24);
dimension(cv(0,130,dimensionBaseZ),cv(65,130,dimensionBaseZ),'65 mm',[0,-12,0]);
dimension(cv(65,0,dimensionBaseZ),cv(65,130,dimensionBaseZ),'130 mm',[-14,0,0],24);
dimension(cv(65,95,0),cv(65,95,24),'24 mm',[ -10,0,0],24);
if(MODEL.variant==='E'){
 let points=[];for(let a=0;a<=64;a++)points.push(cv(32.5+20*Math.cos(a*Math.PI/32),28+20*Math.sin(a*Math.PI/32),-2.2));line(dims,points,0x296f9a,true);text(dims,'Ø40 / LS',cv(32.5,52,-2.5),28);
 line(dims,[cv(32.5,123,-2.5),cv(78,120,-2.5)]);text(dims,'MIC Ø2',cv(82,116,-2.5),28);
 text(dims,'LED + Lichtleiter',cv(32.5,104,-2.5),42);
}else{text(dims,'Akustikpositionen beispielhaft',cv(45,-25,-2.5),90);}
text(dims,'Kabine / Front',cv(MODEL.variant==='E'?32.5:45,-28,-2.5),55);
for(const g of Object.values(components))selectable(g);
// Camera fitting follows only visible geometry and works in both drawing modes.
fitCamera=function(direction){
 installation.updateMatrixWorld(true);let bb=new THREE.Box3();installation.traverseVisible(o=>{if(o.isMesh||o.isLine||o.isSprite){let owner=o;while(owner.parent&&owner.parent!==installation)owner=owner.parent;const kind=owner.userData.kind||'',remote=kind.startsWith('remote');if(installState.focus==='module'&&remote||installState.focus==='controls'&&(!remote||kind==='remote-wire'))return;if(!o.geometry.boundingBox)o.geometry.computeBoundingBox();bb.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld));}});if(bb.isEmpty())return;
 let center=bb.getCenter(new THREE.Vector3()),dir=direction||camera.position.clone().sub(controls.target);if(dir.length()<.1)dir.set(-155,95,-275);dir.normalize();let right=new THREE.Vector3().crossVectors(camera.up,dir).normalize();if(right.length()<.1){camera.up.set(0,0,-1);right.crossVectors(camera.up,dir).normalize();}let up=new THREE.Vector3().crossVectors(dir,right),tan=Math.tan(camera.fov*Math.PI/360),dist=0;
 for(let x of[bb.min.x,bb.max.x])for(let y of[bb.min.y,bb.max.y])for(let z of[bb.min.z,bb.max.z]){let r=new THREE.Vector3(x,y,z).sub(center),depth=r.dot(dir);dist=Math.max(dist,Math.abs(r.dot(up))/tan+depth,Math.abs(r.dot(right))/(tan*camera.aspect)+depth);}
 camera.position.copy(center).addScaledVector(dir,dist*1.12);controls.target.copy(center);controls.update();render();
};
const stepNotes=[null,'Tableau von der Kabinenseite besehen: vier M4-Stehbolzen auf der Rückseite. Öffnungen erstellt der Aufzughersteller. Bei COP-E gilt das Maßbild des bereitgestellten Kurz-Handbuchs.',
 'Bei genutzten LEDs zwei Lichtleiter von vorn einpressen. Lautsprecherfläche und Mikrofon-Schallweg umlaufend zum Tableau abdichten. Keine Schallbrücke zwischen beiden.',
 MODEL.variant==='E'?'Vormontierte Platinenbaugruppe auf vier isolierende Distanzen setzen und verschrauben. Audiohalter, Mikrofon und LEDs gehören im neuen Einbauziel zur Platinenbaugruppe; sie sind nicht separat am Tableau zu montieren.':'Hauptmodul montieren; externe Akustikhalter und LED-Halter separat am tatsächlichen Montageort befestigen und akustisch abdichten.',
 'Der gelbe Notruftaster und die separate Notbeleuchtung sitzen abgesetzt bei den Etagen- und Türtastern. Kontaktleitung an J750 (1 GND / 2 ALARM1), 12-V-Notleuchte an J850 (1 LIGHT_12V / 2 GND) anschließen. Versorgung kommt über SPE von der Zentrale; deren Class-14-ECO steht noch aus. Etagen- und Türtaster bleiben an der vorhandenen Aufzugsteuerung. Anordnung beispielhaft.',
 'Rückseitigen Berührungsschutz aufsetzen. Nutzbare Stehbolzenlänge, Klemmung, Lichtleiter-Luftspalt, Mikrofonabdichtung und Kabelfreigang am realen Tableau prüfen. Anschließend Notruf, Sprache, Anzeigen und Notlicht im Gesamtsystem prüfen.'];
function syncInstallation(rebuild=false){if(rebuild){buildPanel();buildGuides();buildRemoteControls();}
 const installed=installState.mode==='installation';
 for(const[id,g]of Object.entries(components)){const kind=g.userData.kind,offset=explodeOffsets[id]||[0,0,0];g.position.set(...offset.map(v=>installed||state.explode===0?0:v*state.explode/100));g.visible=installed?(kind.startsWith('remote')?installState.remote&&(kind!=='remote-wire'||installState.step>=4):kind==='panel'||(kind==='light'?installState.step>=2&&installState.leds:kind==='board'?installState.step>=3:kind==='wiring'?installState.step>=4:installState.step>=5)):(moduleParts.includes(id)||id==='LICHT'&&installState.leds);}
 if(panelGroup)panelGroup.visible=installed;
 if(lampDiffuser){lampDiffuser.material.color.setHex(installState.notlichtOn?0xfff0c3:0x82919b);lampDiffuser.material.emissiveIntensity=installState.notlichtOn?.6:0;}
 document.querySelector('#install-controls').disabled=!installState.remote;document.querySelector('#install-light-on').disabled=!installState.remote;if(!installState.remote&&installState.focus==='controls')installState.focus='all';
 dims.visible=installed&&installState.dimensions;envelopeMesh.visible=installState.envelope&&(installed||state.explode===0);const gap=5-(6.4-installState.panelThickness),thicknessOkay=installState.panelThickness>=.047*25.4&&installState.panelThickness<=.093*25.4,okay=gap>=.2&&gap<=1&&thicknessOkay;
 document.querySelector('#install-gap').dataset.ok=String(okay);
 document.querySelector('#install-gap').textContent=installState.leds?'Lichtleiter-Luftspalt zum LED-Körper: '+gap.toFixed(1).replace('.',',')+' mm. '+(okay?'Geometrischer Entwurfswert; optisch am Muster prüfen.':!thicknessOkay?'Tableaustärke außerhalb der Herstellervorgabe 1,194–2,362 mm. Passenden Lichtleiter wählen.':'Abstand oder Lichtleiterlänge anpassen; Zielbereich 0,2–1,0 mm.'): 'LEDs bleiben bestückt; Lichtleiter und ihre Tableauöffnungen entfallen.';
 document.querySelector('#install-thickness-value').textContent=installState.panelThickness.toFixed(1).replace('.',',')+' mm';
 document.querySelector('#install-step-note').textContent=stepNotes[installState.step];document.querySelector('#install-step').value=installState.step;
 document.querySelector('#install-prev').disabled=installState.step<=1;document.querySelector('#install-next').disabled=installState.step>=5;
 const sourceCover=backClone.children[0];if(!sourceCover.userData.ownMaterial){sourceCover.material=sourceCover.material.clone();sourceCover.userData.ownMaterial=true;}sourceCover.material.transparent=state.transparent;sourceCover.material.opacity=state.transparent?.18:1;
 document.querySelector('#explode').value=state.explode;document.querySelector('#transparent').checked=state.transparent;
 document.querySelector('#caption').textContent=q.get('title')||MODEL.name+(installed?' · Einbauentwurf':' · Explosion V02');document.querySelector('#sub').textContent='Gemeinsamer Aufbau V02 · Modul 65 × 130 × 24 mm ab Tableau innen · PCB-Umsetzung und Musterpassung offen';
 pickables.length=legacyPickables.length;fitCamera();
}
function setMode(mode){installState.mode=mode==='installation'?'installation':'explosion';installState.focus='all';let active=installState.mode==='installation';all.visible=false;installation.visible=true;ui.hidden=!active;explodeControls.hidden=active;
 document.querySelector('#mode-explosion').setAttribute('aria-pressed',String(!active));document.querySelector('#mode-installation').setAttribute('aria-pressed',String(active));
 document.querySelector('#part').textContent='Bauteil auswählen';syncInstallation();view('iso');
 let url=new URL(location.href);if(active)url.searchParams.set('mode','installation');else url.searchParams.delete('mode');try{history.replaceState(null,'',url);}catch(e){/* Offline file history may be restricted. */}
}
document.querySelector('#mode-explosion').onclick=()=>setMode('explosion');document.querySelector('#mode-installation').onclick=()=>setMode('installation');
document.querySelector('#install-step').onchange=e=>{installState.step=Number(e.target.value);syncInstallation();};
document.querySelector('#install-prev').onclick=()=>{installState.step=Math.max(1,installState.step-1);syncInstallation();};
document.querySelector('#install-next').onclick=()=>{installState.step=Math.min(5,installState.step+1);syncInstallation();};
document.querySelector('#install-thickness').oninput=e=>{installState.panelThickness=Number(e.target.value);syncInstallation(true);};
for(const[id,key]of[['install-leds','leds'],['install-panel-transparent','panelTransparent'],['install-cut','cutaway'],['install-dimensions','dimensions']])document.querySelector('#'+id).onchange=e=>{installState[key]=e.target.checked;syncInstallation(key!=='dimensions');};
document.querySelector('#install-front').onclick=()=>view('front');document.querySelector('#install-side').onclick=()=>view('left');
document.querySelector('#install-remote').onchange=e=>{installState.remote=e.target.checked;syncInstallation();};
document.querySelector('#install-light-on').onchange=e=>{installState.notlichtOn=e.target.checked;syncInstallation();};
document.querySelector('#install-envelope').onchange=e=>{installState.envelope=e.target.checked;syncInstallation();};
for(const[id,focus]of[['install-overview','all'],['install-module','module'],['install-controls','controls']])document.querySelector('#'+id).onclick=()=>{installState.focus=focus;view('iso');};
update=function(){syncInstallation();};
canvas.onclick=e=>{let r=canvas.getBoundingClientRect(),ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2((e.clientX-r.left)/r.width*2-1,-((e.clientY-r.top)/r.height)*2+1),camera);
 const list=installPickables;
 const hits=ray.intersectObjects(list.filter(o=>{let p=o;while(p){if(!p.visible)return false;p=p.parent;}return true;}),false);if(hits.length){let d=hits[0].object.userData.group.userData;document.querySelector('#part').textContent=d.id+' · '+d.name;}};
window.viewer.installation={state:installState,setMode,parts:()=>installInfo,moduleBounds,assemblyAnchors:()=>moduleParts.map(id=>({id,position:components[id].position.toArray()})),geometry:()=>({origin:'COP front/cabin, x right y down z rear; panel inside z=0',mounts:[[4,4],[61,4],[4,126],[61,126]],mountPitch:[57,122],speaker:MODEL.variant==='E'?[32.5,28]:[-38,27.5],speakerPerforation:40,microphone:MODEL.variant==='E'?[32.5,123]:[112,111],microphoneHole:2,leds:MODEL.variant==='E'?[[22.5,113],[42.5,113]]:[[104,75],[124,75]],audioPositionsIllustrative:MODEL.variant!=='E',remoteControls:{illustrative:true,panel:remoteLayout,alarm:[alarmX,alarmY],light:[remoteX,lampY],alarmConnection:'J750/1 GND; J750/2 ALARM1 (potentialfrei)',lightConnection:'J850/1 LIGHT_12V; J850/2 GND (12 V / max. 3 W vorläufig)',floorDoorController:'vorhandene Aufzugsteuerung'},pcbFront:13.6,pcbThickness:1.2,depth:24,panelThickness:installState.panelThickness,lightPipeLength:6.4,lightPipeGap:5-(6.4-installState.panelThickness),hardwareImplemented:false}),visible:()=>Object.entries(components).filter(([id,g])=>g.visible).map(([id])=>id)};
window.viewer.parts=()=>installInfo;window.viewer.anchors=()=>Object.entries(components).map(([id,g])=>({id,world:g.position.toArray()}));
syncInstallation(true);setMode(q.get('mode'));if(q.has('cam'))view(q.get('cam'));
}
