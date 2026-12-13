"""Own printable holders; execute with Shapely installed, optional output path.

STL in millimetres. Copyright © 2026 Jörg Harzmann, ELENA-NC-1.0.
Manufacturing prototype: printed tolerances and retention require sample tests.
"""
from pathlib import Path
import math,sys,json
from shapely.geometry import Point,box,Polygon
from shapely.ops import unary_union,triangulate
from shapely.geometry.polygon import orient
from shapely import constrained_delaunay_triangles
O=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'output/elena_sprechstelle_v01/CAD/Halter'
O.mkdir(parents=True,exist_ok=True)
def disc(x,y,r):return Point(x,y).buffer(r,resolution=48)
def write(name,layers,note):
 layers=[(orient(p,sign=1),a,b) for p,a,b in layers]
 # Layers are solid cross sections with increasing z. Interface faces only
 # cover the set difference so the output has no coincident internal faces.
 tris=[]
 def faces(poly,z,up):
  for t in constrained_delaunay_triangles(poly).geoms:
   pts=[(x,y,z) for x,y in list(orient(t,sign=1).exterior.coords)[:3]]
   if not up:pts.reverse()
   tris.append(pts)
 for i,(poly,z0,z1) in enumerate(layers):
  if i==0:faces(poly,z0,False)
  else:
   prev=layers[i-1][0];faces(poly.difference(prev),z0,False);faces(prev.difference(poly),z0,True)
  if i==len(layers)-1:faces(poly,z1,True)
  for p in list(poly.geoms) if hasattr(poly,'geoms') else [poly]:
   for ring in [p.exterior,*p.interiors]:
    xy=list(ring.coords)
    for (x,y),(xx,yy) in zip(xy,xy[1:]):tris.extend([[(x,y,z0),(xx,yy,z0),(xx,yy,z1)],[(x,y,z0),(xx,yy,z1),(x,y,z1)]])
 data=['solid '+name]
 for a,b,c in tris:
  u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)];n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];ln=math.sqrt(sum(x*x for x in n));n=[x/ln for x in n] if ln else [0,0,0]
  data.append('facet normal '+' '.join(f'{x:.8g}' for x in n));data.append('outer loop')
  for p in [a,b,c]:data.append('vertex '+' '.join(f'{x:.8g}' for x in p))
  data.extend(['endloop','endfacet'])
 data.append('endsolid '+name);(O/(name+'.stl')).write_text('\n'.join(data)+'\n')
 # Exact topological closure check after normal STL coordinate quantization.
 from collections import Counter
 edges=Counter()
 for tri in tris:
  pts=[tuple(round(c,5) for c in p) for p in tri]
  for a,b in zip(pts,pts[1:]+pts[:1]):edges[tuple(sorted([a,b]))]+=1
 assert all(n==2 for n in edges.values()),(name,'non-manifold edge')
 # Coordinates in JSON permit independent dimensional inspection.
 meta={'part':name,'units':'mm','notes':note,'copyright':'© 2026 Jörg Harzmann','license':'LicenseRef-ELENA-NC-1.0','layers':[{'z0':a,'z1':b,'outline':list(p.exterior.coords),'holes':[list(r.coords) for r in p.interiors]} for p,a,b in layers]}
 (O/(name+'.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(name,len(tris),'triangles',flush=True)
ears=unary_union([disc(0,0,27),box(-34,-4,34,4),box(-4,-34,4,34)])
ring=ears.difference(disc(0,0,24))
for x,y in [(-30,0),(30,0),(0,30),(0,-30)]:ring=ring.difference(disc(x,y,1.1))
write('Lautsprecher_Ringhalter',[(ring,0,2)],'Ø54 / Ø48, vier M2-Stutzen im Radius30; 2mm dick. PETG/PA12, vor Serienfertigung Material und Klemmlast prüfen.')
outer=unary_union([box(-17.6,-16.35,17.6,16.35),box(-22,-13,22,-7),box(-22,7,22,13)])
for x in [-19.5,19.5]:
 for y in [-10,10]:outer=outer.difference(disc(x,y,1.1))
lip=outer.difference(box(-13.6,-12.35,13.6,12.35));wall=outer.difference(box(-14.8,-13.55,14.8,13.55))
write('OLED_Rahmenhalter',[(lip,0,1),(wall,1,4)],'PCB-Aufnahme29.6x27.1 für Adafruit326; hinterer Stützrand1mm, vier M2-Stutzen bei x±19.5,y±10.0. Lage am tatsächlichen Display prüfen.')
write('Mikrofon_Dichtung',[(disc(0,0,2).difference(disc(0,0,.5)),0,1.5)],'Silikon-Dichtung OD4 / ID1 / 1.5mm; STL als Formreferenz, flexibles Material mit akustischer Dichtheit prüfen.')
led=disc(0,0,2.8)
for x in [-1.27,1.27]:led=led.difference(disc(x,0,.4))
write('LED_Abstandshuelse',[(led,0,20.5)],'Zwei isolierte Drahtkanäle Ø0.8 / Pitch2.54, OD5.6, Höhe20.5. Temperaturfestes Isoliermaterial; 25mm-LED-Beinlänge vor Kürzen prüfen.')
