"""Complete OPT05 power documentation and net classes; no rule waivers.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,sys,gc
import pcbnew as k
from elena_opt05_zone_fill import refill
gc.disable();sys.path.insert(0,'/work/tools')
from elena_opt05_eco import write,sp,field,sync
from qualify_erc_v03 import parse,kids,one,prop,Q
p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pro=json.loads(p.with_suffix('.kicad_pro').read_text());t=parse(p.with_suffix('.kicad_sch').read_text());ss={str(prop(a,'Reference')[2]):a for a in kids(t,'symbol')};fs={f.GetReference():f for f in b.GetFootprints()}
changes=[]
for q in pro['net_settings']['netclass_patterns']:
 if q['netclass']=='Power':
  old=q.copy();q['netclass']='POWER_2A' if q['pattern'] in ['Net-(D1-Pad2)','Net-(J1-PIN1)','GND_IN','/V24_PROT'] else 'Default';changes.append([old,q.copy()])
known={c['name'] for c in pro['net_settings']['classes']};assert all(q['netclass'] in known for q in pro['net_settings']['netclass_patterns'])
url='https://www.ti.com/lit/ds/symlink/lm76005.pdf'
for name,value in [('Datasheet',url),('Description','3.5-60 V, 5 A synchronous buck converter; 5 V / 4 A ELENA supply')]:sp(ss['U4000'],name,value);field(fs['U4000'],name,value)
# 18–30 V UPS input: 30-V standoff TVS clamps at 48.4 V (rated test pulse),
# below the 50-V input capacitor rating; same SMB land pattern and polarity.
for name,value in [('MPN','SMBJ30A-13-F'),('Manufacturer','Diodes Incorporated'),('LCSC','C135065')]:sp(ss['D2'],name,value);field(fs['D2'],name,value)
sp(ss['D2'],'Value','SMBJ30A');fs['D2'].SetValue('SMBJ30A')
sp(ss['R4020'],'Value','0R / Massebruecke / >=2A');fs['R4020'].SetValue('0R / Massebruecke / >=2A')
for lib in kids(one(t,'lib_symbols'),'symbol'):
 if 'LM76005' in str(lib[1]) or 'LM76002' in str(lib[1]):
  sp(lib,'Datasheet',url);sp(lib,'Description','3.5-60 V, 5 A synchronous buck converter, WQFN-30 RNP with exposed pad')
for text in kids(t,'text'):
 if 'geschuetzter A2-Abgang' in str(text[1]):text[1]=Q(str(text[1]).replace('geschuetzter A2-Abgang','AUX-Abgang, NICHT fuer 55-V-Wandler'))
for f in b.GetFootprints():
 if f.GetReference()=='J1':
  val=f.GetValue().replace('geschuetzter A2-Abgang','AUX-Abgang');f.SetValue(val);sp(ss['J1'],'Value',val)
# New converter is nonisolated. Its VCC bypass needs a low-inductance return,
# not a single surviving thermal spoke in the old primary ground pour.
pad=next(q for q in fs['C4003'].Pads() if q.GetNumber()=='2');pad.SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
# Retain Z-specific pad geometry in an explicitly named local library entry.
f=fs['U10'];new='ESP32_S3_WROOM_OPT5_Z';old=f.GetFPIDAsString();fid=k.LIB_ID('OPT5',new);f.SetFPID(fid);sp(ss['U10'],'Footprint','OPT5:'+new);n=f.Duplicate();n.SetOrientationDegrees(0);n.SetPosition(k.VECTOR2I(0,0));n.SetReference('REF**');n.SetValue(new);k.FootprintSave('/work/OPT5/OPT5.pretty',n)
dru=p.with_suffix('.kicad_dru');text=dru.read_text();text=text.replace('LT3748 manufacturer MSOP land spacing','LM76005 manufacturer WQFN land spacing').replace('(clearance (min 0.19))','(clearance (min 0.20))');dru.write_text(text)
b.BuildConnectivity();refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_text(json.dumps(pro,ensure_ascii=False,indent=2)+'\n');sync(t,p.parent);write(p.with_suffix('.kicad_sch'),t)
(p.parent/'OPT05_Final_Metadata.json').write_text(json.dumps({'netclass_assignments':changes,'new_z_specific_footprint':new,'old_footprint':old,'LM76005_datasheet':url},indent=2)+'\n')
print('Z: power metadata and defined net classes completed',flush=True)

# Synchronize the visible diagram annotation with the electrical D2 value.
p_sch=p.with_suffix('.kicad_sch')
visible=p_sch.read_text().replace('(text "SMBJ33A"','(text "SMBJ30A"').replace('Schutz und isolierte 5-V-Versorgung','Schutz und lokale 5-V-Versorgung')
p_sch.write_text(visible,encoding='utf-8')
