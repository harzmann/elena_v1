"""Conventional tented vias with drills <=0.40 mm, no filling/capping process.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Large power vias become parallel 0.40-mm barrels with preserved total plating.
LTE 0.50-mm vias reduce to 0.40 mm, retaining their original copper lands.
"""
from pathlib import Path
import sys,json,gc,math
import pcbnew as k
from shapely.geometry import Polygon,Point
from shapely import STRtree
from elena_opt05_zone_fill import refill

gc.disable()
for v in sys.argv[1:]:
    p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();layers=list(b.GetEnabledLayers().CuStack());hold=[];log=[]
    masks=[]
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
            for ly in [k.F_Mask,k.B_Mask]:
                if not pad.IsOnLayer(ly):continue
                ps=k.SHAPE_POLY_SET();pad.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
                for j in range(ps.OutlineCount()):
                    o=ps.Outline(j)
                    if o.PointCount()>2:masks.append(Polygon([(o.CPoint(t).x/1e6,o.CPoint(t).y/1e6) for t in range(o.PointCount())]))
    mt=STRtree(masks)
    def pos(q):return q.GetPosition().x/1e6,q.GetPosition().y/1e6
    def V(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
    for old in list(b.GetTracks()):
        if not isinstance(old,k.PCB_VIA) or old.GetDrillValue()<=k.FromMM(.400001):continue
        x,y=pos(old);dr=old.GetDrillValue()/1e6;diam=max(old.GetWidth(ly) for ly in layers)/1e6;net=old.GetNet();locked=old.IsLocked()
        if dr<=.500001:
            assert v=='M',(v,'Review current requirement before reducing a power barrel',dr)
            old.SetDrill(k.FromMM(.4));old.SetFrontTentingMode(k.TENTING_MODE_TENTED);old.SetBackTentingMode(k.TENTING_MODE_TENTED)
            log.append(dict(old_uuid=old.m_Uuid.AsString(),old_drill_mm=dr,new_drill_mm=.4,original_copper_land_retained=True,LTE_peak_current_design_A=2.0,barrel_resistance_upper_ohm_at_18um_plating=.00121));continue
        assert abs(dr-.8)<.001 and diam>=1.599,(v,dr,diam)
        holes=[]
        for q in b.GetTracks():
            if isinstance(q,k.PCB_VIA) and q!=old:
                xx,yy=pos(q);holes.append((Point(xx,yy),q.GetDrillValue()/2e6))
        for f in b.GetFootprints():
            for pad in f.Pads():
                if pad.GetDrillSize().x:holes.append((Point(*pos(pad)),max(pad.GetDrillSize().x,pad.GetDrillSize().y)/2e6))
        chosen=None
        for radius in [.4,.35,.33]:
            for angle in [0,90,45,135,22.5,67.5,112.5,157.5]:
                a=math.radians(angle);dx=round(radius*math.cos(a),6);dy=round(radius*math.sin(a),6);points=[(x-dx,y-dy),(x+dx,y+dy)];okay=True
                for xx,yy in points:
                    pt=Point(xx,yy)
                    if any(pt.distance(h)<r+.2+.251 for h,r in holes):okay=False;break
                    if any(pt.distance(masks[int(j)])<.24 for j in mt.query(pt.buffer(.25))):okay=False;break
                if okay:chosen=points;break
            if chosen:break
        assert chosen,(v,old.m_Uuid.AsString(),'No standard parallel-barrel geometry')
        hold.append(old);b.Remove(old)
        for xx,yy in chosen:
            q=k.PCB_VIA(b);q.SetPosition(V(xx,yy));q.SetViaType(k.VIATYPE_THROUGH);q.SetLayerPair(k.F_Cu,k.B_Cu);q.SetDrill(k.FromMM(.4))
            for ly in layers:q.SetWidth(ly,k.FromMM(.8))
            q.SetNet(net);q.SetLocked(locked);q.SetFrontTentingMode(k.TENTING_MODE_TENTED);q.SetBackTentingMode(k.TENTING_MODE_TENTED);b.Add(q)
        for ly in layers:
            q=k.PCB_TRACK(b);q.SetStart(V(*chosen[0]));q.SetEnd(V(*chosen[1]));q.SetWidth(k.FromMM(.8));q.SetLayer(ly);q.SetNet(net);q.SetLocked(locked);b.Add(q)
        log.append(dict(old_uuid=old.m_Uuid.AsString(),old_drill_mm=dr,new_parallel_drills_mm=[.4,.4],new_copper_lands_mm=[.8,.8],centres_mm=chosen,barrel_copper_cross_section_preserved=True,copper_envelope_within_original_land=True))
    refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
    (p.parent/'OPT05_Standard_Via_Conversion.json').write_text(json.dumps(dict(standard_process='Conventional mechanical through vias, tented both sides; no resin filling or capping',maximum_via_drill_mm=.4,conversions=log),indent=2)+'\n')
    print(v,'standard <=0.40-mm tented via conversions',len(log),flush=True)
