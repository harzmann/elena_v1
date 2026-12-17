"""Documented JLCPCB standard-process geometry, without a custom approval step.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No order, supplier approval request, or assertion of functional qualification.
"""
from pathlib import Path
import sys,json,hashlib,gc
import pcbnew as k
from shapely.geometry import Polygon,Point
from shapely import STRtree

gc.disable()
for v in sys.argv[1:] or ['Z','E','XE','M']:
    p=next((Path('/work/OPT5')/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));layers=list(b.GetEnabledLayers().CuStack());masks=[];owners=[]
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
            for ly in [k.F_Mask,k.B_Mask]:
                if not pad.IsOnLayer(ly):continue
                ps=k.SHAPE_POLY_SET();pad.TransformShapeToPolygon(ps,ly,0,5000,k.ERROR_OUTSIDE)
                for i in range(ps.OutlineCount()):
                    o=ps.Outline(i)
                    if o.PointCount()>2:masks.append(Polygon([(o.CPoint(j).x/1e6,o.CPoint(j).y/1e6) for j in range(o.PointCount())]));owners.append(f.GetReference()+'.'+pad.GetNumber())
    tree=STRtree(masks);problems=[];smallest=1e9;drills=[]
    for q in b.GetTracks():
        if not isinstance(q,k.PCB_VIA):continue
        dr=q.GetDrillValue()/1e6;drills.append(dr);diam=min(q.GetWidth(ly) for ly in layers)/1e6
        if q.GetViaType()!=k.VIATYPE_THROUGH or dr<.29999 or dr>.40001 or diam<.44999 or (diam-dr)/2<.07499:problems.append(dict(uuid=q.m_Uuid.AsString(),reason='Nonstandard through-via geometry',drill_mm=dr,diameter_mm=diam))
        if q.GetFrontTentingMode()!=k.TENTING_MODE_TENTED or q.GetBackTentingMode()!=k.TENTING_MODE_TENTED:problems.append(dict(uuid=q.m_Uuid.AsString(),reason='Via must be tented on both sides'))
        point=Point(q.GetPosition().x/1e6,q.GetPosition().y/1e6)
        for j in tree.query(point.buffer(dr/2+.11)):
            margin=point.distance(masks[int(j)])-dr/2;smallest=min(smallest,margin)
            if margin<.039:problems.append(dict(uuid=q.m_Uuid.AsString(),reason='Insufficient mask coverage margin at hole',mask=owners[int(j)],margin_mm=margin))
    assert len(layers)==4
    result=dict(pcb_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),standard_process_geometry_passed=not problems,individual_supplier_process_approval_required=False,copper_layers=4,via_drill_range_mm=[min(drills),max(drills)],via_type='Mechanical through, tented both sides',minimum_mask_opening_to_hole_edge_mm=round(smallest,6),mask_registration_basis_mm=.02,green_soldermask=True,resin_filling=False,copper_capping=False,HDI=False,problems=problems,manufacturer_sources=['https://jlcpcb.com/help/article/pcb-via-covering','https://jlcpcb.com/blog/how-to-avoid-pitfalls-in-pcb-design','https://jlcpcb.com/blog/basic-design-of-solder-mask','https://jlcpcb.com/blog/ultimate-guide-to-qfn-package'],functional_qualification_separate=True)
    out=p.parent/'Manufacturing';out.mkdir(exist_ok=True);(out/'Standard_Process_Audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    order=dict(quantity_pcbs=25,quantity_assembled=25,layers=4,board_thickness_nominal_mm=1.2 if v in ['E','XE'] else 1.6,material='Standard FR-4',solder_mask='Green',surface_finish='ENIG',via_covering='Tented',minimum_via_hole_mm=.3,maximum_via_hole_mm=.4,via_filling='None',via_capping='None',blind_buried_microvias=False,custom_lamination=False,custom_stencil_process=False,SMT_only=True,assembly_sides=1 if v=='M' else 2,individual_process_confirmation_required=False,native_dielectric_values='Nominal design reference, not a bespoke laminate order',ordered=False)
    (out/'JLC_Standard_Order_Parameters.json').write_text(json.dumps(order,indent=2)+'\n')
    print(v,'standard-process geometry',not problems,'mask/hole minimum',round(smallest,4),'mm','issues',len(problems),flush=True)
    assert not problems,problems[:10]
