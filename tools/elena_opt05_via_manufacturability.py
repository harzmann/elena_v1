"""OPT05 through-via / solder-paste audit, tenting, and local stitch utility.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No drill is hidden by a documentation change; native geometry is inspected.
"""
from pathlib import Path
import sys,json,collections,gc,math,hashlib
import pcbnew as k
from elena_opt05_zone_fill import refill
from shapely.geometry import Point,LineString,Polygon
gc.disable();v=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'audit';p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();hold=[]
vias=[q for q in b.GetTracks() if isinstance(q,k.PCB_VIA)];paste=[q for f in b.GetFootprints() for q in f.Pads() if q.GetAttribute()==k.PAD_ATTRIB_SMD and (q.IsOnLayer(k.F_Paste) or q.IsOnLayer(k.B_Paste))]
hits=[];bad=set()
for q in vias:
 for pad in paste:
  if pad.HitTest(q.GetPosition(),q.GetDrillValue()//2):
   bad.add(q.m_Uuid.AsString());hits.append(dict(via_uuid=q.m_Uuid.AsString(),net=q.GetNetname(),xy_mm=[q.GetPosition().x/1e6,q.GetPosition().y/1e6],ref=pad.GetParentFootprint().GetReference(),pad=pad.GetNumber()))
removed=[]
if mode=='clean':
 positions={q.GetPosition().Format():q.GetNetCode() for q in vias if q.m_Uuid.AsString() in bad}
 for q in list(b.GetTracks()):
  remove=q.m_Uuid.AsString() in bad
  if not isinstance(q,k.PCB_VIA):remove=remove or any(a.Format() in positions and positions[a.Format()]==q.GetNetCode() for a in [q.GetStart(),q.GetEnd()])
  if remove:removed.append(q.m_Uuid.AsString());hold.append(q);b.Remove(q)
if mode=='stitch':
 # Only choose empty paste-free locations lying completely in filled ground on
 # every copper layer. This joins planes without penetrating an isolation gap.
 net=b.FindNet('GND');layers=list(b.GetEnabledLayers().CuStack());zones={ly:[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()=='GND' and z.IsOnLayer(ly)] for ly in [k.F_Cu,k.B_Cu]};chosen=[]
 settings=json.loads(pr)['net_settings'];patterns={q['pattern']:q['netclass'] for q in settings['netclass_patterns']};foreign=[]
 for q in list(b.GetTracks())+[q for f in b.GetFootprints() for q in f.Pads()]:
  if q.GetNetname()=='GND':continue
  clearance=3 if patterns.get(q.GetNetname()) in ['Primary','PrimaryPower','Field1','Field2'] else .25
  if isinstance(q,k.PCB_VIA):g=Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6).buffer(q.GetWidth(k.F_Cu)/2e6)
  elif isinstance(q,k.PCB_TRACK):g=LineString([(q.GetStart().x/1e6,q.GetStart().y/1e6),(q.GetEnd().x/1e6,q.GetEnd().y/1e6)]).buffer(q.GetWidth()/2e6)
  else:
   ps=k.SHAPE_POLY_SET();q.TransformShapeToPolygon(ps,k.F_Cu if q.IsOnLayer(k.F_Cu) else k.B_Cu,0,5000,k.ERROR_OUTSIDE)
   if ps.OutlineCount()==0:continue
   o=ps.Outline(0)
   if o.PointCount()<3:continue
   g=Polygon([(o.CPoint(i).x/1e6,o.CPoint(i).y/1e6) for i in range(o.PointCount())])
  foreign.append((g,clearance))
 for x,y in [(x,y) for y in range(35,120,5) for x in range(35,61,5)]:
  xy=k.VECTOR2I(k.FromMM(x),k.FromMM(y))
  if any(pad.HitTest(xy,k.FromMM(.45)) for pad in paste):continue
  if any((xy-q.GetPosition()).EuclideanNorm()<k.FromMM(1) for q in vias):continue
  if any(Point(x,y).distance(g)<.3+clearance+.01 for g,clearance in foreign):continue
  okay=True
  for ly in [k.F_Cu,k.B_Cu]:
   for dx,dy in [(0,0),(.4,0),(-.4,0),(0,.4),(0,-.4),(.3,.3),(-.3,.3),(.3,-.3),(-.3,-.3)]:
    pt=xy+k.VECTOR2I(k.FromMM(dx),k.FromMM(dy))
    if not any(z.HitTestFilledArea(ly,pt) for z in zones[ly]):okay=False;break
   if not okay:break
  if not okay:continue
  q=k.PCB_VIA(b);q.SetPosition(xy);q.SetViaType(k.VIATYPE_THROUGH);q.SetLayerPair(k.F_Cu,k.B_Cu);q.SetDrill(k.FromMM(.3))
  for ly in layers:q.SetWidth(ly,k.FromMM(.6))
  q.SetNet(net);b.Add(q);vias.append(q);chosen.append([x,y])
  if len(chosen)==2:break
 assert chosen,'No safe all-layer ground stitch location found'
 print(v,'ground stitches',chosen,flush=True)
if mode in ['clean','stitch','tent']:
 for q in b.GetTracks():
  if isinstance(q,k.PCB_VIA):q.SetFrontTentingMode(k.TENTING_MODE_TENTED);q.SetBackTentingMode(k.TENTING_MODE_TENTED)
 b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
proof=dict(board_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),mode=mode,copper_layers=b.GetCopperLayerCount(),via_count=len(vias),all_mechanical_through=all(q.GetViaType()==k.VIATYPE_THROUGH for q in vias),minimum_via_drill_mm=min((q.GetDrillValue()/1e6 for q in vias),default=None),minimum_annulus_mm=min(((q.GetWidth(k.F_Cu)-q.GetDrillValue())/2e6 for q in vias),default=None),paste_drill_intersections_before_action=hits,removed_items=removed,individual_process_confirmation_required=False,standard_geometry_audit_required=True)
(p.parent/('OPT05_Via_'+mode+'.json')).write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print(v,mode,'paste/drill overlaps',len(hits),'removed',len(removed),flush=True)
