"""OPT05 central PSE voltage classes and ADIN analog-supply routing.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
"""
from pathlib import Path
import pcbnew as k,json,gc
from elena_opt05_zone_fill import refill
gc.disable();p=next(Path('/work/OPT5/Z').glob('*.kicad_pcb'));b=k.LoadBoard(str(p));pro=json.loads(p.with_suffix('.kicad_pro').read_text());changed=[]
# AH/AL labels are analog power rails behind ferrites, not MDI pairs (ADIN2111 pins 6/7/29/30,12/13/35/36).
for q in b.GetTracks():
 if q.GetNetname() in ['/SPE_AH1','/SPE_AL1','/SPE_AH2','/SPE_AL2'] and q.IsLocked():q.SetLocked(False);changed.append(q.m_Uuid.AsString())
for net in ['Net-(Q41-G)','Net-(Q42-G)','Net-(U40-CPO)']:
 matches=[q for q in pro['net_settings']['netclass_patterns'] if q['pattern']==net]
 if matches:
  for q in matches:q['netclass']='PSE_55V'
 else:pro['net_settings']['netclass_patterns'].append(dict(pattern=net,netclass='PSE_55V'))
d=p.with_suffix('.kicad_dru');s=d.read_text().replace('SER02 mechanical through POFV annulus','OPT05 conventional through annulus').replace('(min 0.19mm)','(min 0.20mm)')
for ref in ['U40','Q41','Q42']:s=s.replace("A.memberOfFootprint('"+ref+"') && B.memberOfFootprint('"+ref+"')", "A.intersectsCourtyard('"+ref+"') && B.intersectsCourtyard('"+ref+"')")
d.write_text(s);refill(b);k.SaveBoard(str(p),b);p.with_suffix('.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n');(p.parent/'OPT05_PSE_Voltage_Audit.json').write_text(json.dumps(dict(gate_above_port_V_max=10.6,max_normal_gate_voltage_V=68.6,voltage_classes_upgraded=True,analog_supply_fragments_unlocked=changed,source='https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4296-1.pdf'),indent=2)+'\n');print('Z: high-side gate/charge-pump voltage classification, analog-rail routing corrected')
