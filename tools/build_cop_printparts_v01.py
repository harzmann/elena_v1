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
O=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'output/elena_cop_v01/CAD/Halter'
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
mounts=[(4,4),(61,4),(4,126),(61,126)]
base=box(0,0,65,130)
for x,y in mounts:base=base.difference(disc(x,y,2.25))
e=base.difference(disc(32.5,27.5,23)).difference(disc(32.5,123,1.5))
for x in [22.5,42.5]:e=e.difference(disc(x,113,2.6))
for x,y in [(4.5,27.5),(60.5,27.5),(32.5,55.5)]:e=e.difference(disc(x,y,.9))
write('COP_E_Fronttraeger',[(e,0,1.6)],'Eigene Geometrie65x130x1.6; M4-Raster57x122; bevorzugt FR4-CNC; STL nur Maß-/Prototypreferenz.')
write('COP_XE_Fronttraeger',[(base,0,1.6)],'Eigene Geometrie65x130x1.6; M4-Raster57x122; FR4-CNC.')
write('COP_Rueckdeckel_PC',[(box(0,0,65,130),0,.6)],'PC0.6mm flach, Klebe-/Clipaufnahmen getrennt; Schutzwirkung, Befestigung und Werkstoff am Muster prüfen.')
write('COP_Cliphuelse',[(disc(0,0,3.9).difference(disc(0,0,3.4)),0,3.2)],'TPU95A-Klemmhuelse OD7.8 ID6.8x3.2 für rundeM4-DistanzmutterOD7.0; Passung/Retention vor Fertigung abstimmen; vier Stück.')
write('COP_M4_Distanzhuelse_12',[(disc(0,0,3.4).difference(disc(0,0,2.25)),0,12)],'Elektrisch isolierende Hülse OD6.8 ID4.5 Länge12mm; vier Stück, FR4/PA.')
write('COP_Speaker_Dichtung',[(disc(0,0,25).difference(disc(0,0,23)),0,.5)],'Geschlossenzelliger Schaum OD50.0 ID46, komprimiert0.5mm; akustisch umlaufend dicht.')
mh=box(0,0,25,25).difference(disc(12.5,12.5,1.5))
write('COP_XE_Mikrofonhalter',[(mh,0,1.6)],'25x25x1.6mm, Schallöffnung3mm; Kapsel9.7mm rückseitig mit Dichtung und Haltering befestigen; Doppelklebefolie, COP-Schallöffnung mindestens3mm.')
sh=box(0,0,60,60).difference(disc(30,30,23))
for x,y in [(4,4),(56,4),(4,56),(56,56)]:sh=sh.difference(disc(x,y,1.6))
for x,y in [(2,30),(58,30),(30,58)]:sh=sh.difference(disc(x,y,.9))
write('COP_XE_Speakerhalter',[(sh,0,1.6)],'Eigener60x60-Halter fürK50FL; Raster52x52; Originalhalterbefestigung nicht öffentlich bemaßt, Mustervergleich erforderlich.')

# Three-ear clamp: footprint does not require holes in the customer COP.
ears=unary_union([disc(-28,0,1.9),disc(28,0,1.9),disc(0,28,1.9),box(-29.9,-2,-25.5,2),box(25.5,-2,29.9,2),box(-2,25.5,2,29.9)])
bolts=unary_union([disc(-28,0,.9),disc(28,0,.9),disc(0,28,.9)])
a=disc(0,0,27).difference(disc(0,0,25.2)).union(ears).difference(bolts)
b=disc(0,0,27).difference(disc(0,0,24.25)).union(ears).difference(bolts)
write('COP_Speaker_Haltering',[(a,0,1.7),(b,1.7,2.9)],'PA12 prototype; z1.6..4.5 assembled. Rim captured above z3.3; three M1.6x6 countersunk screws with nuts; clearance hole1.8; counterbores in carrier only, never customer COP. Confirm diaphragm clearance and clamp force on sample.')
write('COP_Mikrofon_Dichtung',[(disc(0,0,4.75).difference(disc(0,0,1.5)),0,.5)],'Closed-cell foam OD9.5 ID3 thickness0.5; adhesive around acoustic aperture, keep capsule port clear.')
write('COP_Mikrofon_Haltering',[(disc(0,0,6).difference(disc(0,0,4.95)),0,4)],'Elastic electronically compatible adhesive to FR4; retains9.7mm capsule behind3mm sound hole; assembled z2.1..6.1. Material/cure and vibration test required.')
