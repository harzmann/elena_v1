from pathlib import Path
import sys
sys.argv=['route','Z'];exec(Path('/work/route_residual_v03.py').read_text().split('pairs=json.loads')[0])
a=byid['29e9d3ac-ceb7-4b7b-9c84-d7965937e788'];z=byid['470837a9-667f-4321-b2c6-7f3470e0bc50']
assert route(a,z,a.GetNet(),a.GetNetCode()),'3V3 bridge path unavailable'
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);print('3V3 zone bridge routed',flush=True)
