"""Copyright (c) 2026 Jörg Harzmann. Synthetic offline image check, never a production data seeder."""
import os
import tempfile
from pathlib import Path
import time
import json
import resource
import faulthandler
import signal
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

if os.name != "posix" or os.environ.get("ELENA_SALES_BENCHMARK") != "isolated-container":
    raise SystemExit("Run only inside the isolated --network none benchmark container")
faulthandler.register(signal.SIGUSR1)
temporary = tempfile.TemporaryDirectory(prefix="elena-sales-benchmark-")
database = os.environ.get("ELENA_SALES_BENCHMARK_DATABASE_URL")
if database and database != "postgresql+psycopg://elena:local-test-only@postgres:5432/elena_sales_benchmark":
    raise SystemExit("Only the dedicated disposable benchmark database is allowed")
os.environ.update(ELENA_ENVIRONMENT="test", ELENA_DATABASE_URL=database or "sqlite:///"+str(Path(temporary.name)/"benchmark.db"),
    ELENA_DEV_SIGNING_KEY="synthetic-test-signing-key-"+"x"*40, ELENA_SIP_MANAGEMENT_ENABLED="false", ELENA_MQTT_ENABLED="false")

import jwt
from sqlalchemy import insert
from fastapi.testclient import TestClient
from elena.db import Base, factory, now
from elena import models as m
from elena.api import app
from elena.sales_analysis import windows
from elena.settings import settings

engine = factory().kw["bind"]
Base.metadata.create_all(engine)
win = windows(12)
with factory()() as db:
    customer = m.Customer(name="SYNTHETIC BENCHMARK ONLY")
    db.add(customer); db.flush(); customer_id = customer.id
    db.add(m.Membership(subject="benchmark", role="operator_admin"))
    for index in range(25):
        asset = m.Asset(customer_id=customer_id, name=f"SYNTHETIC lift {index}")
        db.add(asset); db.flush()
        device = m.Device(asset_id=asset.id, name=asset.name, credential_hash=uuid4().hex*2, check_due_at=now()+timedelta(days=1))
        db.add(device); db.flush()
        rows=[]; at=win["reference_start"]
        while at < win["end"]:
            rows.append({"id":str(uuid4()), "device_id":device.id, "bucket":at, "samples":60, "trips":1,
                "load_sum":2700, "load_samples":60, "max_load":45, "fault_samples":0, "fault_episodes":0,
                "observed_seconds":3600, "counter_seconds":3600, "counter_invalid":0, "moving_seconds":30,
                "quality_counts":{"measured":60}, "sources":{"elena":60}, "floor_arrivals":{"1":1}})
            at+=timedelta(hours=1)
        db.execute(insert(m.Aggregate),rows); db.commit()
    del rows
print("Synthetic aggregates ready", flush=True)
token=jwt.encode({"sub":"benchmark","aud":"elena-dev","iss":"elena-local","iat":now(),"exp":now()+timedelta(minutes=10)},settings().dev_signing_key,algorithm="HS256")
headers={"Authorization":"Bearer "+token}
with TestClient(app) as client:
    def request(index):
        start=time.perf_counter()
        response=client.get('/api/v1/sales/insights?weeks=12',headers=headers)
        assert response.status_code == 200,response.text[:100]
        assert response.content.count(b'"asset_id"') == 25
        print(f"Reader {index} finished in {time.perf_counter()-start:.3f}s", flush=True)
        return round(time.perf_counter()-start,3)
    at=time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as pool: times=list(pool.map(request,range(5)))
    elapsed=time.perf_counter()-at
    start=time.perf_counter()
    report=client.post('/api/v1/sales/reports',headers=headers,json={"customer_id":customer_id,"weeks":12,"language":"en"})
    assert report.status_code == 201,report.text[:100]
    pdf=client.get('/api/v1/sales/reports/'+report.json()['id']+'/export.pdf',headers=headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b'%PDF')
    print(json.dumps({"success":True,"database":engine.dialect.name,"devices":25,"parallel_readers":5,"weeks_per_window":12,
        "durations_seconds":times,"concurrent_elapsed_seconds":round(elapsed,3),
        "report_seconds":round(time.perf_counter()-start,3),"pdf_bytes":len(pdf.content),
        "peak_rss_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),"voice_quality_exercised":False}))
temporary.cleanup()
