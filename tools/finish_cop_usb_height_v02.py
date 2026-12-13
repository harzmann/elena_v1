"""Low-profile 100uF bulk capacitor and USB D- laser escapes, one variant.
Copper lands D/D8 of Panasonic FT and both KiCad6.3mm footprints are identical.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import json,sys
import pcbnew as k
S=Path('/work/COP2');v=sys.argv[1];p=S/f'KiCad/{v}/ELENA_COP_{v}_V02.kicad_pcb';pro=p.with_suffix('.kicad_pro').read_bytes();b=k.LoadBoard(str(p));fs={f.GetReference():f for f in b.GetFootprints()}
f=fs['C706'];old=str(f.GetFPID().GetLibItemName());new=old.replace('6.3x7.7','6.3x5.8');folder=S/'KiCad/COP.pretty'
if old!=new:(folder/(new+'.kicad_mod')).write_text((folder/(old+'.kicad_mod')).read_text().replace('6.3x7.7','6.3x5.8'))
f.SetFPID(k.LIB_ID('COP',new));f.SetValue('100u /25V')
models=list(f.Models());f.Models().clear()
for m in models:m.m_Filename=m.m_Filename.replace('6.3x7.7','6.3x5.8');f.Add3DModel(m)
usb={q.GetNumber():q for q in fs['J100'].Pads() if q.GetNumber()};a,z=usb['A7'],usb['B7'];assert a.GetNetCode()==z.GetNetCode();newvias=[]
for pad in [a,z]:
 pos=pad.GetPosition()
 if any(isinstance(t,k.PCB_VIA) and t.GetPosition()==pos for t in b.GetTracks()):continue
 via=k.PCB_VIA(b);via.SetPosition(pos);via.SetViaType(k.VIATYPE_MICROVIA);via.SetLayerPair(k.In4_Cu,k.B_Cu);via.SetDrill(k.FromMM(.1));via.SetWidth(k.In4_Cu,k.FromMM(.25));via.SetWidth(k.B_Cu,k.FromMM(.25));via.SetNet(pad.GetNet());b.Add(via);newvias.append([pos.x/1e6,pos.y/1e6])
t=k.PCB_TRACK(b);t.SetStart(a.GetPosition());t.SetEnd(z.GetPosition());t.SetLayer(k.In4_Cu);t.SetWidth(k.FromMM(.15));t.SetNet(a.GetNet());b.Add(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_bytes(pro)
report={'C706':{'old_footprint':old,'footprint':'COP:'+new,'value':'100u /25V','manufacturer':'Panasonic','mpn':'EEEFT1E101AP','height_nominal_mm':5.8,'height_max_mm':6.1,'source':'https://industrial.panasonic.com/ww/products/pt/aluminum-cap-smd/models/EEEFT1E101AP','pad_geometry_changed':False},'USB_DN_microvias_B_In4':newvias,'USB_DN_local_bridge_mm':.15}
(S/f'engineering/Low_Profile_USB_{v}.json').write_text(json.dumps(report,indent=2)+'\n');print(v,report)
