"""Preserve KiCad's escaped flat-net names across XML netlist round trips.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
XML uses literal slashes; native flat labels use {slash} inside the root name.
"""
from pathlib import Path
import sys,xml.etree.ElementTree as ET,json,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();p=next((Path('/work/OPT5')/sys.argv[1]).glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pr=p.with_suffix('.kicad_pro').read_bytes()
def flat(name):return name[:1]+name[1:].replace('/','{slash}') if name.startswith('/') else name.replace('/','{slash}')
canon={(a.attrib['ref'],a.attrib['pin']):flat(n.attrib['name']) for n in ET.parse(p.parent/'Netlist.xml').findall('.//net') for a in n.findall('node')};mapping={};changes=[]
for f in b.GetFootprints():
 for q in f.Pads():
  name=canon.get((f.GetReference(),q.GetNumber()))
  if name and name!=q.GetNetname():
   old=q.GetNetname();net=b.FindNet(name)
   if net is None:net=k.NETINFO_ITEM(b,name);b.Add(net)
   q.SetNet(net);mapping[old]=name;changes.append([f.GetReference(),q.GetNumber(),old,name])
for q in list(b.GetTracks())+list(b.Zones()):
 if q.GetNetname() in mapping:q.SetNet(b.FindNet(mapping[q.GetNetname()]))
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pr)
assert k.ExportSpecctraDSN(b,str(p.with_suffix('.dsn')))
(p.parent/'OPT05_Net_Name_Audit.json').write_text(json.dumps(changes,indent=2)+'\n');print(sys.argv[1],len(changes),'escaped native pad names restored',flush=True)
