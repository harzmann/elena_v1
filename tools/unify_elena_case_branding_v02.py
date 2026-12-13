from pathlib import Path
import json,sys
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
R=Path(r'Z:\Entwicklung\pico_notruf_datenlogger');O=R/'output/elena_v02';pdfmetrics.registerFont(TTFont('AR',r'C:\Windows\Fonts\arial.ttf'));MM=72/25.4
D={};w=12*1109/1418
for b,L,name in [('Z',208.55,'Zentrale'),('I',208.55,'8/8 DI/DO'),('M',101.6,'4G/LTE')]:
 tw=pdfmetrics.stringWidth(name,'AR',4*MM)/MM;left=5+w+6
 D[b]={'panel':[L,41.15],'logo':[-L/2+5+w/2,12.575,w,12],'title':[-L/2+left+tw/2,12.575,tw,5.5],'copyright':[L/2-30,-17,50,1.8],'label':name,'logo_left_mm':5,'logo_top_mm':2,'logo_height_mm':12}
 if b=='M':D[b].update(holes=[[-20,-7,7,7],[20,-7,7,7]],main=[-20,1.5,14,2],aux=[20,1.5,14,2])
(O/'Logo/Gehaeuse_Druckpositionen.json').write_text(json.dumps(D,ensure_ascii=False,indent=2),encoding='utf-8')
p=R/'tools/build_elena_viewer_v02.py';s=p.read_text(encoding='utf-8');s=s.replace("tp('title','ELENA  |  '+label);tp('subtitle','Elevator Network Assistent');tp('copyright','© 2026 Jörg Harzmann');","tp('title',B.label);tp('copyright','© 2026 Jörg Harzmann');")
s=s.replace("textPlane(lid,str,a[0],a[1],65.42,a[2],a[3]);", "caseText(lid,str,a[0],a[1],65.42,a[2],a[3]);")
needle="s=s.replace(\"m.s.name==='IO Board'\""
insert="""s=s.replace('function prism(parent', '''function caseText(parent,str,x,y,z,w,h){const c=document.createElement('canvas'),ctx=c.getContext('2d');ctx.font='64px Arial';const tw=ctx.measureText(str).width;c.width=Math.ceil(tw+8);c.height=88;ctx.font='64px Arial';ctx.fillStyle='#0B2545';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(str,c.width/2,44);const tex=new THREE.CanvasTexture(c);tex.encoding=THREE.sRGBEncoding;const plane=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({map:tex,transparent:true,side:THREE.DoubleSide,depthWrite:false}));plane.position.set(x,y,z);parent.add(plane);return plane;}
function prism(parent''')
"""
s=s.replace(needle,insert+needle);p.write_text(s,encoding='utf-8')
print('Uniform layout: logo width',w,'height 12; left 5; top 2 mm on all modules')
