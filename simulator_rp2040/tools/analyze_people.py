"""Summarize real SD person logs; input files may span rotations and runs."""
import argparse,csv,json,math
from collections import defaultdict
from pathlib import Path


def analyze(paths):
 runs=defaultdict(lambda:{'arrived':0,'completed':0,'suppressed':0,'step_back':0,'ended':False,'wait':[],'ride':[],'seen':set()})
 for path in paths:
  with Path(path).open(encoding='utf-8-sig',newline='') as f:
   for row in csv.DictReader(f):
    run=runs[row['run']];seq=int(row['sequence'])
    if seq in run['seen']:continue
    run['seen'].add(seq);event=row['event']
    if event=='ARRIVAL':run['arrived']+=1
    if event=='SUPPRESSED':run['suppressed']+=1
    if event=='STEP_BACK':run['step_back']+=1
    if event=='RUN_END':run['ended']=True
    if event=='EXITED':
     run['completed']+=1;run['wait'].append(int(row['wait_ms'])/1000);run['ride'].append(int(row['ride_ms'])/1000)
 result={}
 for key,run in runs.items():
  data={k:v for k,v in run.items() if k not in ('wait','ride','seen')}
  data['not_completed']=run['arrived']-run['completed']
  for field in ('wait','ride'):
   values=sorted(run[field]);data[field+'_mean_s']=round(sum(values)/len(values),3) if values else None
   data[field+'_p95_s']=values[math.ceil(.95*len(values))-1] if values else None
  result[key]=data
 return result


if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('logs',nargs='+',type=Path);parser.add_argument('--output',type=Path)
 args=parser.parse_args();text=json.dumps(analyze(args.logs),indent=2,ensure_ascii=False)
 if args.output:args.output.write_text(text+'\n',encoding='utf-8')
 else:print(text)
