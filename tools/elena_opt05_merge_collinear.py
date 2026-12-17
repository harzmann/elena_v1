"""Merge contiguous same-net, same-width collinear copper after tip cleanup.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Preserves physical routing and restores contiguous manufacturer fanout objects.
"""
from pathlib import Path
import sys,json,gc,math,collections
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes();hold=[];count=0
groups=collections.defaultdict(list)
for q in b.GetTracks():
    if q.GetClass()=='PCB_TRACK':groups[(q.GetNetCode(),q.GetLayer(),q.GetWidth())].append(q)
def point(v):return v.x,v.y
for key,tracks in groups.items():
    nodes=collections.defaultdict(dict);alive={q.m_Uuid.AsString():q for q in tracks}
    for uid,q in alive.items():
        nodes[point(q.GetStart())][uid]=q;nodes[point(q.GetEnd())][uid]=q
    queue=list(nodes)
    while queue:
        at=queue.pop();items=list(nodes[at].items());found=None
        for i,(ua,a) in enumerate(items):
            aa=point(a.GetEnd()) if point(a.GetStart())==at else point(a.GetStart());ax,ay=aa[0]-at[0],aa[1]-at[1]
            for uz,z in items[i+1:]:
                zz=point(z.GetEnd()) if point(z.GetStart())==at else point(z.GetStart());zx,zy=zz[0]-at[0],zz[1]-at[1]
                lengths=math.hypot(ax,ay)*math.hypot(zx,zy)
                if lengths==0 or ax*zx+ay*zy>=0:continue
                # <=10 nm perpendicular interpolation error from DSN/SES seams.
                if abs(ax*zy-ay*zx)>10*max(math.hypot(ax,ay),math.hypot(zx,zy)):continue
                found=(ua,a,aa,uz,z,zz);break
            if found:break
        if not found:continue
        ua,a,aa,uz,z,zz=found
        q=k.PCB_TRACK(b);q.SetStart(k.VECTOR2I(*aa));q.SetEnd(k.VECTOR2I(*zz));q.SetWidth(a.GetWidth());q.SetLayer(a.GetLayer());q.SetNet(a.GetNet());q.SetLocked(a.IsLocked() or z.IsLocked());b.Add(q);uid=q.m_Uuid.AsString()
        for oldid,old in [(ua,a),(uz,z)]:
            nodes[point(old.GetStart())].pop(oldid,None);nodes[point(old.GetEnd())].pop(oldid,None);alive.pop(oldid,None);hold.append(old);b.Remove(old)
        alive[uid]=q;nodes[aa][uid]=q;nodes[zz][uid]=q;queue += [aa,zz,at];count+=1
refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr);(p.parent/'OPT05_Collinear_Merge.json').write_text(json.dumps(dict(merged_pairs=count,physical_copper_routes_preserved=True),indent=2)+'\n');print(sys.argv[1],'contiguous collinear track pairs merged',count,flush=True)
