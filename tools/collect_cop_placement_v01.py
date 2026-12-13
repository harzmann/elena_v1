"""Read final native positions for documentation; never modify the PCB."""
from pathlib import Path
import pcbnew as k,json
r=Path('/work/COP');b=k.LoadBoard(str(r/'KiCad/E/ELENA_COP_E_V01.kicad_pcb'));out=[]
for f in b.GetFootprints():
 if f.GetReference().startswith('H'):continue
 a=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer() in [k.F_CrtYd,k.B_CrtYd]]
 if not a:a=[f.GetBoundingBox(False,False)]
 bb=[min(q.GetX() for q in a)/1e6,min(q.GetY() for q in a)/1e6,max(q.GetRight() for q in a)/1e6,max(q.GetBottom() for q in a)/1e6];ref=f.GetReference();fp=str(f.GetFPID().GetLibItemName());h=10.2 if ref=='U41' else 10.5 if 'CP_Elec_10x10.5' in fp else 7.7 if 'CP_Elec_6.3x7.7' in fp else 7.25 if 'PhoenixContact_MC' in fp else 4.1 if 'JST_GH' in fp else 3.26 if ref=='J100' else 3.2 if ref=='U10' else 5.2 if ref in ['K1','K2'] else 5.5 if ref in ['L400','L401'] else 3.0 if ref in ['L600','L620'] else 4.8 if ref=='T400' else 2.8 if 'C_1210' in fp else 1.5 if 'C_0805' in fp else 1.0
 out.append({'ref':ref,'value':f.GetValue(),'footprint':fp,'center':[(bb[0]+bb[2])/2,(bb[1]+bb[3])/2],'origin':[f.GetPosition().x/1e6,f.GetPosition().y/1e6],'angle':f.GetOrientationDegrees(),'side':'F' if f.GetLayer()==k.F_Cu else 'B','courtyard':bb,'height_mm':h,'pads':[{'pin':p.GetNumber(),'net':p.GetNetname(),'x':p.GetPosition().x/1e6,'y':p.GetPosition().y/1e6} for p in f.Pads() if p.GetNumber()]})
(r/'engineering/Bestueckung.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print('Native documentation positions',len(out))
