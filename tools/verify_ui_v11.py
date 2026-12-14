from pathlib import Path
import subprocess,sys,os,shutil,json,time
sys.stdout.reconfigure(encoding="utf-8")
R=Path(__file__).absolute().parents[1];T=Path.home()/".codex/tmp/elena-internet-web";O=R/"tmp/internet_v11";data=T/"ui-test.sqlite"
# This database is private to this test run; repeated runs use a fresh name.
data=T/("ui-test-"+str(time.time_ns())+".sqlite")
env=os.environ.copy();env.update(ELENA_ENVIRONMENT="development",ELENA_DATABASE_URL="sqlite:///"+data.as_posix(),ELENA_DEV_PASSWORD="local-pilot-browser-test",ELENA_DEV_SIGNING_KEY="ui-test-signing-"+"x"*40,ELENA_INTERNAL_TOKEN="ui-test-internal-"+"x"*40,ELENA_TELEMETRY_PEPPER="ui-test-pepper-"+"x"*40,ELENA_MEDIA_TOKEN="ui-test-media-"+"x"*40,ELENA_ARI_PASSWORD="ui-test-ari-"+"x"*40,ELENA_ARI_ENABLED="false",PYTHONPATH=str(R/"webzentrale/backend"))
seed="from elena.db import Base,factory; from elena.cli import seed; from elena.models import Membership; from sqlalchemy import select; db=factory()(); Base.metadata.create_all(db.bind); seed(db); m=db.scalar(select(Membership).where(Membership.subject=='pilot-admin')); m.sip_endpoint='operator01'; m.sip_secret='ui-test-only-secret'; db.commit()"
subprocess.run([sys.executable,"-c",seed],env=env,check=True,stdout=subprocess.DEVNULL)
for folder in ("src","public","tools","tests"):shutil.copytree(R/"webzentrale/frontend"/folder,T/folder,dirs_exist_ok=True)
shutil.copy2(R/"webzentrale/frontend/playwright.config.ts",T/"playwright.config.ts")
config=(R/"webzentrale/frontend/vite.config.ts").read_text().replace("127.0.0.1:8000","127.0.0.1:18091")
(T/"vite.config.ts").write_text(config)
api_log=(O/"ui-api.log").open("w",encoding="utf-8");vite_log=(O/"ui-vite.log").open("w",encoding="utf-8")
a=subprocess.Popen([sys.executable,"-m","uvicorn","elena.api:app","--host","127.0.0.1","--port","18091","--no-access-log"],env=env,cwd=T,stdout=api_log,stderr=subprocess.STDOUT)
v=subprocess.Popen(["C:/Program Files/nodejs/node.exe",str(T/"node_modules/vite/bin/vite.js"),"--host","127.0.0.1","--port","18092","--strictPort"],cwd=T,stdout=vite_log,stderr=subprocess.STDOUT)
try:
 import urllib.request
 for _ in range(40):
  try:
   urllib.request.urlopen("http://127.0.0.1:18092",timeout=1);urllib.request.urlopen("http://127.0.0.1:18091/health/ready",timeout=1);break
  except Exception:time.sleep(.25)
 else:raise RuntimeError("UI test servers not ready")
 test_env=os.environ.copy();test_env.update(ELENA_E2E_URL="http://127.0.0.1:18092",ELENA_E2E_PASSWORD="local-pilot-browser-test")
 with (O/"browser-tests.log").open("w",encoding="utf-8") as log:result=subprocess.run(["C:/Program Files/nodejs/node.exe",str(T/"node_modules/@playwright/test/cli.js"),"test","--workers","1"],env=test_env,cwd=T,stdout=log,stderr=subprocess.STDOUT)
 shutil.copytree(T/"test-results",O/"browser",dirs_exist_ok=True);print((O/"browser-tests.log").read_text());raise SystemExit(result.returncode)
finally:
 a.terminate();v.terminate();a.wait(timeout=15);v.wait(timeout=15);api_log.close();vite_log.close()
