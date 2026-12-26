"""Copyright (c) 2026 Jörg Harzmann. Inventory interfaces are reported or configured facts, scoped without disclosing credentials."""
import pytest
from .conftest import headers


@pytest.mark.parametrize('latest,expected',[
    ({},None),({'source':'elena'},None),({'source':'simulator'},None),
    ({'source':'csv'},'csv'),({'source':'modbus'},'modbus'),({'source':'digital_io'},'digital_io'),
    ({'source':'elena','acquisition':{'protocol':'modbus_tcp'}},'modbus_tcp'),
    ({'source':'simulator','acquisition':{'protocol':'canopen_lift','origin':'simulated'}},'canopen_lift'),
    ({'source':'csv','acquisition':None},'csv'),
])
def test_interfaces_use_reported_metadata_without_inventing_transport(client,db,dataset,latest,expected):
    device=dataset['da'];device.latest=latest;db.commit()
    detail=client.get('/api/v1/devices/'+device.id,headers=headers('reader'))
    assert detail.status_code==200
    result=detail.json()
    assert result['data_interface']==expected and result['voice_interfaces']==['p100','sip']
    assert 'p100_id' not in result and 'sip_endpoint' not in result and 'credential_hash' not in result
    listed=client.get('/api/v1/devices',headers=headers('reader')).json()
    assert len(listed)==1 and listed[0]['id']==device.id and listed[0]['data_interface']==expected
    assert client.get('/api/v1/devices/'+dataset['db'].id,headers=headers('reader')).status_code==404


def test_missing_voice_configuration_does_not_infer_sip_or_p100_from_device_type(client,db,dataset):
    device=dataset['da'];device.p100_id=None;device.sip_endpoint=None;device.archived_at=dataset['a'].created_at;db.commit()
    result=client.get('/api/v1/devices/'+device.id,headers=headers('reader')).json()
    assert result['kind']=='elena' and result['voice_interfaces']==[] and result['data_interface'] is None
    assert result['archived_at'] and not result['can_edit'] and not result['can_archive']
    assert not result['check_overdue'] and result['check_calls_enabled']
