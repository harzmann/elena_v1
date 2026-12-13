import unittest,time,json
from pathlib import Path
dest=Path('/lab/reports');dest.mkdir(exist_ok=True)
suite=unittest.defaultTestLoader.discover('/lab/tests',pattern='test_*.py');start=time.monotonic()
with (dest/'tests.log').open('w') as stream:r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report={'kind':'native C++ software-in-the-loop; not ESP32 CPU/peripheral emulation','tests':r.testsRun,'failures':[(str(t),e) for t,e in r.failures],'errors':[(str(t),e) for t,e in r.errors],'success':r.wasSuccessful(),'seconds':round(time.monotonic()-start,2)}
if r.wasSuccessful():
    from remote_p100 import call
    try:report['cross_container_p100']=[call(kind) for kind in (1,2,3)]
    except Exception as e:report['success']=False;report['integration_error']=repr(e)
(dest/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report));raise SystemExit(0 if report['success'] else 1)
