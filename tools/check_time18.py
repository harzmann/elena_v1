"""Exercise actual simulator time gating, timestamp validity and UI priority."""
from pathlib import Path
import os,subprocess,sys,json,hashlib
ROOT=Path(__file__).absolute().parents[1]
OUT=ROOT/'output/software_v11_rtc_station/Pruefungen';OUT.mkdir(parents=True,exist_ok=True)
LOCAL=Path(os.environ['LOCALAPPDATA'])/'NotrufTime18Tests';LOCAL.mkdir(exist_ok=True)
for name,report in [('native_time18','Zeitsperren'),('native_clock18','NTP_Zustandsautomat')]:
    source=ROOT/('tests/'+name+'.cpp');exe=LOCAL/(name+'.exe')
    cmd=[sys.executable,'-m','ziglang','c++','-std=c++17','-O1','-target','x86_64-windows-gnu','-I',str(ROOT/'tests/clock18_stubs'),'-I',str(ROOT/'firmware/include'),str(source),'-o',str(exe)]
    r=subprocess.run(cmd,cwd=Path(sys.executable).parent,capture_output=True,text=True);assert r.returncode==0,r.stderr
    r=subprocess.run([str(exe)],capture_output=True,text=True);assert r.returncode==0,r.stdout+r.stderr
    proof=json.loads(r.stdout);proof['source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    (OUT/(report+'.json')).write_text(json.dumps(proof,indent=2),encoding='utf-8');print(json.dumps(proof))
