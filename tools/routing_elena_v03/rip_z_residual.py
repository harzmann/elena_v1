from pathlib import Path
import sys
requested=sys.argv[1] if len(sys.argv)>1 else '/SPE_C6';sys.argv=['rip','Z'];exec(Path('/work/route_residual_v03.py').read_text().split('pairs=json.loads')[0])
name=requested;original=list(b.GetTracks());oldids={t.m_Uuid.AsString():t for t in original};soft=[]
for t in original:
 if not isinstance(t,k.PCB_VIA) and patterns.get(t.GetNetname())!='PSE_55V' and t.GetNetname() not in {'/SPE_C6','Net-(Q41-D)','Net-(Q41-G)','Net-(U30-P1_LED1{slash}TX2P4)','Net-(U30-P2_LED1{slash}TX2P4)','Net-(Q42-D)','/PCM_TX'}:
  g=LineString([(t.GetStart().x/1e6,t.GetStart().y/1e6),(t.GetEnd().x/1e6,t.GetEnd().y/1e6)]).buffer(t.GetWidth()/2e6);soft.append((g,t))
keys={g.wkb for g,t in soft};obstacles[:]=[q for q in obstacles if q[0].wkb not in keys]
result=False
for d in json.loads(report.read_text())['unconnected_items']:
 try:a,z=[byid[i['uuid']] for i in d['items']]
 except KeyError:continue
 if a.GetNetname()==name:result=route(a,z,a.GetNet(),a.GetNetCode());break
assert result,'No path even with existing traces movable'
new=[t for t in b.GetTracks() if t.m_Uuid.AsString() not in oldids];remove=[]
for og,t in soft:
 if t.GetNetname()==name:continue
 cl=.5 if patterns.get(t.GetNetname())=='PSE_55V' else classes[patterns.get(t.GetNetname(),'Default')]['clearance']
 for nt in new:
  if not nt.IsOnLayer(t.GetLayer()):continue
  ng=Point(nt.GetPosition().x/1e6,nt.GetPosition().y/1e6).buffer(nt.GetWidth(t.GetLayer())/2e6) if isinstance(nt,k.PCB_VIA) else LineString([(nt.GetStart().x/1e6,nt.GetStart().y/1e6),(nt.GetEnd().x/1e6,nt.GetEnd().y/1e6)]).buffer(nt.GetWidth()/2e6)
  if og.distance(ng)<cl+.02:remove.append(t);break
assert len(remove)<=35,('Excessive local rip-up',len(remove))
ledger=[{'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'layer':t.GetLayerName()} for t in remove]
for t in remove:b.Remove(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(path),b);(folder/('Ripup_'+str(abs(hash(name)))+'.json')).write_text(json.dumps({'target':name,'new_items':len(new),'removed':ledger},indent=2));print('Routed',name,'with',len(new),'new items; displaced',len(remove),'old track segments',flush=True)
