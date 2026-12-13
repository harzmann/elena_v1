"""Own parametric BoTouch assembly, manufacturing drawings and offline viewer.

Vendor enclosure reconstructed from drawing 1K5410.065.01; verify on sample.
Copyright © 2026 Jörg Harzmann, LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,base64,shutil,math,html
R=Path(__file__).resolve().parents[1];H=R/'hardware/elena_sprechstelle_v01';E=H/'engineering';O=R/'output/elena_sprechstelle_v01';C=O/'CAD';C.mkdir(parents=True,exist_ok=True)
cfg=json.loads((R/'hardware/elena_v02/engineering/Sprechstelle_BoTouch/Projektvorgaben.json').read_text(encoding='utf-8'))
cfg['status']='BoTouch-Konstruktion V01; Gehäuse aus Herstellerzeichnung rekonstruiert, Musterabgleich offen'
cfg['microphone_pcb_target']['connector']='JST-GH 6 / 1,25 mm / +3V3,GND,BCLK,GND,WS,SD'
cfg['microphone_pcb_target']['size_mm']=[22,14,.8]
cfg['microphone_pcb_target']['sound_port_mm']=[4,7]
cfg['microphone_pcb_target']['mounting_holes_mm']=[[2,2],[2,12]]
cfg['front_panel']['microphone_port_center_mm']=[73,90]
cfg['main_pcb_target']['front_plane_z_target_mm']=-25
cfg['main_pcb_target']['cable_slot']={'center_mm':[66.75,74.75],'size_mm':[11,4]}
cfg['adapter_plate']=cfg.pop('carrier_target')
cfg['adapter_plate'].pop('cable_led_slot',None);cfg['adapter_plate'].pop('second_led_hole',None)
cfg['adapter_plate']['microphone_cable_slot']={'center_mm':[73.75,69.75],'size_mm':[12,4]}
cfg['adapter_plate']['led_holes']={'diameter_mm':6,'centers_mm':[[83.75,76.75],[122.75,76.75]]}
cfg['user_interface']['button']={'order_number':'AV09C703D240K','manufacturer':'APEM','panel_hole_mm':19.2,'bezel_diameter_mm':22,'back_depth_mm':13.5,'type':'SPST-NO, nicht beleuchtet, vergoldete Kontakte','source':'https://www.apem.com/panel-switches/pushbutton-switches/av-19-tactile/av09c703d240k'}
cfg['user_interface']['leds']={'yellow':'Kingbright L-53LYD','green':'Kingbright L-53LGD','lead_length_min_mm':25,'series_resistance_ohm':1000,'note':'Montage auf B-Seite, isolierende Abstandshülsen; Leuchtdichte am Muster prüfen.'}
cfg['coordinates']={'front_plate_origin_outer_mm':[2.75,2.75],'main_origin_outer_mm':[22,18],'carrier_origin_outer_mm':[15,16],'front_plate_z_mm':0,'carrier_front_z_mm':-15,'main_pcb_front_z_mm':-25,'positive_z':'nach vorn'}
(E/'Mechanik.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
logo=base64.b64encode((R/'output/elena_v02/Logo/ELENA_Logo_Transparent.png').read_bytes()).decode()
def holes_grille():return [(42+x*3,65+y*3,1) for x in range(-7,8) for y in range(-7,8) if (x*3)**2+(y*3)**2<21**2]
front=[(116,65,9.6),(73,90,.5),(96,90,2.6),(135,90,2.6)]+holes_grille()
carrier=[(3,17,1.6),(133,17,1.6),(3,67,1.6),(133,67,1.6),(29.75,51.75,26),(103.75,51.75,14),*[(x,y,1.35) for x,y in [(10,7),(126,7),(62,69),(126,69),(10,78)]],(83.75,76.75,3),(122.75,76.75,3)]
def svg(name,w,h,r,circles,rectangles=(),printfront=False):
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><g fill="none" stroke="#172e42" stroke-width="0.15"><rect x="0" y="0" width="{w}" height="{h}" rx="{r}"/>']
 for x,y,rr in circles:s.append(f'<circle cx="{x}" cy="{y}" r="{rr}"/>')
 for x,y,ww,hh,rr in rectangles:s.append(f'<rect x="{x-ww/2}" y="{y-hh/2}" width="{ww}" height="{hh}" rx="{rr}"/>')
 s.append('</g>')
 if printfront:
  s.append(f'<image x="5" y="2" width="9.385049" height="12" xlink:href="data:image/png;base64,{logo}"/>')
  for x,y,text,size,anchor in [(18,10,'Sprechstelle',4,'start'),(116,47,'NOTRUF',3.3,'middle'),(112,42,'STATUS',2.2,'middle'),(96,100,'RUF',2,'middle'),(135,100,'VERBINDUNG',2,'middle'),(73,100,'MIKROFON',1.8,'middle'),(155,107,'© 2026 Jörg Harzmann',1.7,'end')]:s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial" font-size="{size}" fill="#0b2545">{text}</text>')
 s.append('</svg>');(C/(name+'.svg')).write_text(''.join(s),encoding='utf-8')
def dxf(name,w,h,r,circles,rectangles=()):
 # True radii and unscaled millimetres. Origin bottom-left, SVG top-left.
 entities=[]
 def line(x1,y1,x2,y2):entities.extend(['0','LINE','8','CUT','10',str(x1),'20',str(h-y1),'11',str(x2),'21',str(h-y2)])
 def arc(cx,cy,rad,a,z):entities.extend(['0','ARC','8','CUT','10',str(cx),'20',str(h-cy),'40',str(rad),'50',str(a),'51',str(z)])
 def rr(cx,cy,ww,hh,rad):
  x=cx-ww/2;y=cy-hh/2
  line(x+rad,y,x+ww-rad,y);line(x+ww,y+rad,x+ww,y+hh-rad);line(x+ww-rad,y+hh,x+rad,y+hh);line(x,y+hh-rad,x,y+rad)
  for xx,yy,a,z in [(x+rad,y+rad,90,180),(x+ww-rad,y+rad,0,90),(x+ww-rad,y+hh-rad,270,360),(x+rad,y+hh-rad,180,270)]:arc(xx,yy,rad,a,z)
 rr(w/2,h/2,w,h,r)
 for x,y,rad in circles:entities.extend(['0','CIRCLE','8','CUT','10',str(x),'20',str(h-y),'40',str(rad)])
 for x,y,ww,hh,rad in rectangles:rr(x,y,ww,hh,rad)
 header=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']
 (C/(name+'.dxf')).write_text('\n'.join(header+entities+['0','ENDSEC','0','EOF'])+'\n',encoding='ascii')
for name,w,h,r,cc,rs,pf in [
 ('Frontplatte_160_5x110_5',160.5,110.5,7.25,front,[(112,28,24,13,1)],True),
 ('Halteplatte_FR4_136x84',136,84,2,carrier,[(73.75,69.75,12,4,1)],False),
 ('Rueckhaube_Anschlussausschnitte',140.6,45,.1,[],[(103.3,21.2,11,6,1),(32.3,23.6,20,12,1)],False),
 ('Einbauausschnitt_148x98',148,98,2,[],[],False)]:svg(name,w,h,r,cc,rs,pf);dxf(name,w,h,r,cc,rs)
assets=R/'output/elena_v02/Interaktiv/assets'
template=(R/'tools/sprechstelle_viewer_v01.html').read_text(encoding='utf-8')
placements=E/'Bestueckung_Hauptplatine.json';ps=json.loads(placements.read_text()) if placements.exists() else []
holders={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (C/'Halter').glob('*.json')}
template=template.replace('/*MODEL*/','const MODEL='+json.dumps(cfg,ensure_ascii=False)+';const PARTS='+json.dumps(ps,ensure_ascii=False)+';const HOLDERS='+json.dumps(holders,ensure_ascii=False)+';const LOGO="data:image/png;base64,'+logo+'";')
for n in ['three.min.js','OrbitControls.js']:template=template.replace('<!--'+n+'-->','<script>'+ (assets/n).read_text(encoding='utf-8')+'</script>')
licensefile=R/'LICENSES/ThreeJS_MIT.txt'
if not licensefile.exists():licensefile=Path(r'C:\Users\harzmann.EH-SYSTEMHAUS\Documents\GitHub\elena_v1\LICENSES/ThreeJS_MIT.txt')
if licensefile.exists():template=template.replace('</aside>','<details><summary>Three.js / OrbitControls · MIT</summary><pre style="white-space:pre-wrap;font-size:10px">'+html.escape(licensefile.read_text(encoding='utf-8'))+'</pre></details></aside>')
(O/'ELENA_Sprechstelle_Interaktiv.html').write_text(template,encoding='utf-8')
print('Created own SVG/DXF drawings, mechanical model and offline viewer')
