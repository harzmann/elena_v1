"""Feed the ESP32 central's actual C++ encoder into the existing API (isolated test DB)."""
import ctypes,json,os
from datetime import datetime,timezone
import pytest
from elena.schemas import TelemetryInput

@pytest.fixture
def encoded():
    path=os.environ.get('ELENA_CENTRAL_NATIVE_DLL')
    if not path:pytest.skip('Set ELENA_CENTRAL_NATIVE_DLL to the V0.10 native test core')
    c=ctypes.CDLL(path);p=ctypes.c_void_p;i=ctypes.c_int;u=ctypes.c_uint
    c.lift_new.argtypes=[i];c.lift_new.restype=p;c.lift_delete.argtypes=[p];c.lift_delete.restype=None
    c.lift_telemetry.argtypes=[p,u,i,u,ctypes.c_char_p,i];c.lift_telemetry.restype=i
    model=c.lift_new(2)
    def encode(simulated=True,epoch=None):
        out=ctypes.create_string_buffer(2048)
        assert c.lift_telemetry(model,int(datetime.now(timezone.utc).timestamp()) if epoch is None else epoch,simulated,1,out,len(out))
        return json.loads(out.value)
    yield encode
    c.lift_delete(model)

def test_actual_central_sample_commit_duplicate_and_identity(client,dataset,encoded):
    sample=encoded();TelemetryInput.model_validate(sample)
    headers={'Authorization':'Bearer '+dataset['tokens'][0],'X-ELENA-Device-Id':dataset['da'].id}
    identity=client.get('/api/v1/ingest/identity',headers=headers).json()
    assert identity['kind']=='elena' and identity['device_id']==dataset['da'].id
    first=client.post('/api/v1/ingest/telemetry',headers=headers,json=sample)
    assert first.status_code==200 and first.json()['accepted'] and not first.json()['duplicate']
    assert 'simulated' in first.json()['quality']
    again=client.post('/api/v1/ingest/telemetry',headers=headers,json=sample)
    assert again.status_code==200 and again.json()['accepted'] and again.json()['duplicate']
    sample['metrics']['trips']+=1
    assert client.post('/api/v1/ingest/telemetry',headers=headers,json=sample).status_code==409
    headers['X-ELENA-Device-Id']=dataset['db'].id
    assert client.post('/api/v1/ingest/telemetry',headers=headers,json=sample).status_code==403

def test_central_measured_inputs_and_unknown_time_follow_contract(client,dataset,encoded):
    sample=encoded(False,0);TelemetryInput.model_validate(sample)
    assert sample['measured_at'] is None and sample['source']=='elena' and sample['quality']=='measured'
    assert 'trips' not in sample['metrics'] and 'floor' not in sample['metrics']
    result=client.post('/api/v1/ingest/telemetry',headers={'Authorization':'Bearer '+dataset['tokens'][0]},json=sample)
    assert result.status_code==200 and result.json()['accepted']
    assert 'time_unknown' in result.json()['quality']
