# Copyright (c) 2026 Joerg Harzmann. Native SIP operator-state bridge for the isolated pilot reference endpoint.
import hashlib,json,re,signal,time
from pathlib import Path
import httpx
from sqlalchemy import select
from elena.db import factory
from elena.models import Call
from elena.settings import settings

BASE=Path(__file__).parent
REPORT=BASE/'native-state-report.json'
STATE=BASE/'native-state-checkpoint.json'
stop=False

def stopping(*args):
 global stop
 stop=True

signal.signal(signal.SIGTERM,stopping)
cfg=settings();started=time.monotonic();sessions=json.loads(STATE.read_text()) if STATE.exists() else {}
for entry in sessions.values():entry['sent_at']=0
sent=errors=0
def checkpoint():
 tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps(sessions));tmp.chmod(0o600);tmp.replace(STATE)
with httpx.Client(base_url=cfg.ari_url+'/',auth=(cfg.ari_user,cfg.ari_password),timeout=2) as ari:
 while not stop and time.monotonic()-started<18000:
  try:
   with factory()() as db:
    rows=[(c.id,c.state,c.ended_at is not None) for c in db.scalars(select(Call).where(Call.endpoint=='reference102',Call.created_at>=__import__('datetime').datetime.now(__import__('datetime').timezone.utc)-__import__('datetime').timedelta(hours=5)))]
   for identity,state,ended in rows:
    entry=sessions.get(identity)
    if entry is None:
     if ended:continue
     response=ari.get('channels/'+identity+'/variable',params={'variable':'ELENA_REFERENCE_NONCE'})
     if response.status_code!=200:continue
     nonce=response.json().get('value','')
     if not re.fullmatch('[0-9a-f]{32}',nonce):continue
     entry=sessions[identity]={'session':nonce,'sequence':0,'state':'','sent_at':0,'ended':False}
    if entry['ended']:continue
    phase=state if state in {'ended','interrupted'} else ('ended' if ended else state)
    if phase not in {'identifying','waiting','connecting','connected','ended','interrupted'}:continue
    at=time.monotonic()
    if phase==entry['state'] and at-entry['sent_at']<10:continue
    entry['sequence']+=1
    checkpoint()  # Write ahead: retries after a process restart never reuse a state sequence.
    body=json.dumps({'session':entry['session'],'sequence':entry['sequence'],'state':phase},separators=(',',':'))
    response=ari.put('endpoints/sendMessage',params={'to':'pjsip:reference102','from':'sip:elena@elena.fleeton.info','body':body},json={'variables':{'Content-Type':'application/json'}})
    response.raise_for_status();sent+=1;entry.update(state=phase,sent_at=at,ended=phase in {'ended','interrupted'})
   REPORT.write_text(json.dumps({'pid':__import__('os').getpid(),'uptime_s':time.monotonic()-started,'sent':sent,'errors':errors,'calls':len(sessions),'active':sum(not x['ended'] for x in sessions.values())}))
  except Exception as e:
   errors+=1
   REPORT.write_text(json.dumps({'pid':__import__('os').getpid(),'uptime_s':time.monotonic()-started,'sent':sent,'errors':errors,'error_type':type(e).__name__}))
  time.sleep(.25)
