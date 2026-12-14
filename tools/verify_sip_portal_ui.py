from pathlib import Path
import subprocess,sys,os,shutil,time,json
from datetime import datetime,timedelta,timezone
import jwt
sys.stdout.reconfigure(encoding="utf-8")
R=Path(__file__).absolute().parents[1];T=Path.home()/".codex/tmp/elena-internet-web";O=R/"tmp/sip_portal"
fixture=sorted((Path.home()/".codex/tmp").glob("elena-sip-test-*"),key=lambda p:p.stat().st_mtime)[-1]
command=['docker','compose','-f',str(fixture/'compose.json')]
port=subprocess.run(command+['port','edge','443'],capture_output=True,text=True,check=True).stdout.strip().rsplit(':',1)[1]
envdata=dict(x.split('=',1) for x in (fixture/'.env').read_text().splitlines() if '=' in x)
for folder in ("src","public","tools","tests"):shutil.copytree(R/"webzentrale/frontend"/folder,T/folder,dirs_exist_ok=True)
shutil.copy2(R/"webzentrale/frontend/playwright.config.ts",T/"playwright.config.ts")
(T/'vite.config.ts').write_text('import {defineConfig} from "vite";import react from "@vitejs/plugin-react";export default defineConfig({plugins:[react()],server:{proxy:{"/api":{target:"https://localhost:'+port+'",secure:false,ws:true}}}});')
log=(O/'ui-vite.log').open('w',encoding='utf-8')
v=subprocess.Popen(['C:/Program Files/nodejs/node.exe',str(T/'node_modules/vite/bin/vite.js'),'--host','127.0.0.1','--port','18092','--strictPort'],cwd=T,stdout=log,stderr=subprocess.STDOUT)
try:
 import urllib.request
 for _ in range(40):
  try:urllib.request.urlopen('http://127.0.0.1:18092',timeout=1);break
  except Exception:time.sleep(.25)
 at=datetime.now(timezone.utc);token=jwt.encode({'sub':'operator-a','aud':'elena-dev','iss':'elena-local','iat':at,'exp':at+timedelta(minutes=30)},envdata['INTERNAL_TOKEN'],algorithm='HS256')
 env=os.environ.copy();env.update(ELENA_E2E_URL='http://127.0.0.1:18092',ELENA_E2E_TOKEN=token,ELENA_E2E_CA_FILE=str(fixture/'tls/server.crt'))
 with (O/'browser-tests.log').open('w',encoding='utf-8') as output:
  result=subprocess.run(['C:/Program Files/nodejs/node.exe',str(T/'node_modules/@playwright/test/cli.js'),'test','sip-connections.spec.ts','--workers','1'],env=env,cwd=T,stdout=output,stderr=subprocess.STDOUT)
 shutil.copytree(T/'test-results',O/'browser',dirs_exist_ok=True);print((O/'browser-tests.log').read_text());raise SystemExit(result.returncode)
finally:
 v.terminate();v.wait(timeout=15);log.close()
