from pathlib import Path
import sys
sys.argv=['route','Z'];exec(Path('/work/route_residual_v03.py').read_text().split('pairs=json.loads')[0])
a=byid['80232cf1-c3f6-4724-b2a4-44b4a1762bde'];z=byid['470837a9-667f-4321-b2c6-7f3470e0bc50']
assert route(a,z,a.GetNet(),a.GetNetCode()),'3V3 bridge path unavailable'
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);print('3V3 zone bridge routed',flush=True)
