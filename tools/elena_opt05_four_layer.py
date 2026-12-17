"""Prepare genuine four-layer OPT05 routing with >=0.3-mm mechanical vias.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
Original releases are untouched. This creates a routing candidate, not a release.
Native electrical/clearance constraints remain authoritative after SES import.
"""
from pathlib import Path
import sys,copy,json,shutil,gc,xml.etree.ElementTree as ET
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
from elena_opt05_eco import write,sp,sync
from qualify_erc_v03 import parse,kids,one,prop,Q
S=Path('/work/OPT5');v=sys.argv[1];p=next((S/v).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pro=json.loads(p.with_suffix('.kicad_pro').read_text());t=parse(p.with_suffix('.kicad_sch').read_text());ss={str(prop(a,'Reference')[2]):a for a in kids(t,'symbol')};retired=[]
assert not (p.parent/'OPT05_Four_Layer.json').exists(),'One-shot conversion already applied'
shutil.copy2(p,p.parent/'Before_Four_Layer.kicad_pcb.bak')
# Keep only verified external high-current routes and SPE pair geometry. Everything
# else is routed anew with the four enabled copper layers and the new drill rule.
patterns={q['pattern']:q['netclass'] for q in pro['net_settings']['netclass_patterns']}
kept=0;removed=0
for q in list(b.GetTracks()):
 retain=not isinstance(q,k.PCB_VIA) and q.GetLayer() in [k.F_Cu,k.B_Cu] and (q.GetWidth()>=k.FromMM(.6) or any(s in q.GetNetname() for s in ['SPE_','MDI_','T1L_','ANT_']) or (v=='Z' and patterns.get(q.GetNetname())=='PSE_55V'))
 if retain:q.SetLocked(True);kept+=1
 else:retired.append(q);b.Remove(q);removed+=1
for z in list(b.Zones()):
 if any(z.IsOnLayer(l) for l in [k.In3_Cu,k.In4_Cu]):retired.append(z);b.Remove(z)
 else:z.UnFill()
b.SetCopperLayerCount(4);enabled=b.GetEnabledLayers();enabled.RemoveLayer(k.In3_Cu);enabled.RemoveLayer(k.In4_Cu);b.SetEnabledLayers(enabled)
changed=[]
for f in b.GetFootprints():
 dupe=[]
 for q in f.Pads():
  if q.GetAttribute()==k.PAD_ATTRIB_PTH and any(z.GetNumber()==q.GetNumber() and z.GetAttribute()==k.PAD_ATTRIB_SMD for z in f.Pads()):dupe.append(q)
 if dupe:
  for q in dupe:retired.append(q);f.Remove(q)
  name=str(f.GetFPID().GetLibItemName())+'_OPT5';f.SetFPID(k.LIB_ID('SMT',name));k.FootprintSave(str(S/'SMT.pretty'),f);sp(ss[f.GetReference()],'Footprint','SMT:'+name);changed.append(dict(ref=f.GetReference(),removed_embedded_drills=len(dupe),footprint='SMT:'+name))
 f.SetLocked(True)
for q in pro['net_settings']['classes']:
 q['via_diameter']=max(.6,q['via_diameter']);q['via_drill']=max(.3,q['via_drill'])
pro['board']['design_settings']['rules']['min_through_hole_diameter']=.3
pro['board']['design_settings']['rules']['min_via_diameter']=.6
# Match anonymous schematic nets to the newly generated power drawing; no topology
# is inferred from proximity. Every pad is assigned by exact reference/pin netlist.
def flat_net(name):
 return (name[:1]+name[1:].replace('/','{slash}')) if name.startswith('/') else name.replace('/','{slash}')
canon={(a.attrib['ref'],a.attrib['pin']):flat_net(n.attrib['name']) for n in ET.parse(p.parent/'Netlist.xml').findall('.//net') for a in n.findall('node')}
mapping={}
for f in b.GetFootprints():
 for q in f.Pads():
  key=(f.GetReference(),q.GetNumber())
  if key in canon:
   old=q.GetNetname();name=canon[key];net=b.FindNet(name)
   if net is None:net=k.NETINFO_ITEM(b,name);b.Add(net)
   q.SetNet(net)
   if old!=name:mapping[old]=name
for q in b.GetTracks():
 if q.GetNetname() in mapping:q.SetNet(b.FindNet(mapping[q.GetNetname()]))
sync(t,p.parent);write(p.with_suffix('.kicad_sch'),t)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_text(json.dumps(pro,ensure_ascii=False,indent=2)+'\n')
# Native stackup export follows after routing. DSN contains precisely four layers.
assert k.ExportSpecctraDSN(b,str(p.with_suffix('.dsn')))
(p.parent/'OPT05_Four_Layer.json').write_text(json.dumps(dict(layers=4,minimum_via_drill_mm=.3,minimum_via_diameter_mm=.6,removed_copper_items=removed,retained_external_critical_tracks=kept,modified_footprints=changed,status='routing candidate; ERC/DRC required',drc_exclusions_added=False),indent=2)+'\n')
print(v,'4 layers, 0.3-mm through vias,',removed,'retired items,',kept,'critical tracks retained',flush=True)
