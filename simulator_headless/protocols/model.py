"""Copyright (c) 2026 Jörg Harzmann. Bounded reference signals and declarative mapping.

This is an original laboratory profile, not a manufacturer's controller image.
"""
import math
import struct

STATES = ['START','BEREIT','TUER ZU','VERRIEGELN','ANFAHREN','FAHRT','BREMSEN','BUENDIG','TUER AUF','OFFEN','LICHTSCHRANKE','UEBERLAST','NOTHALT','NETZAUSFALL','BEFREIUNG','BRANDFAHRT','INSPEKTION','WARTUNG','TUERFEHLER','SICHERHEIT']
# The offsets belong exclusively to the ELENA reference profile.
FIELDS = [
 ('state_id',0,'u16',1),('floor',1,'i16',1),('target',2,'i16',1),
 ('position_mm',3,'i32',1),('speed_mm_s',5,'i32',1),('door_pct',7,'u16',.1),
 ('load_pct',8,'u16',.1),('trips',9,'u32',1),('fault',11,'u16',1),
 ('direction',12,'i16',1),('moving',13,'u16',1),('up',14,'u16',1),
 ('down',15,'u16',1),('car',16,'u16',1),('running',17,'u16',1),
 ('paused',18,'u16',1),('epoch',19,'u32',1),('door_state',21,'u16',1)]
FORMATS = {'u16':'>H','i16':'>h','u32':'>I','i32':'>i','f32':'>f'}
DOORS = ['closed','opening','open','closing','blocked','fault','unknown']


def reference_values(s, epoch=0):
    values = {name: s.get(name, 0) for name, *_ in FIELDS}
    values.update(epoch=epoch, moving=bool(s.get('speed_mm_s',0)) and s.get('running',False) and not s.get('paused',False))
    door = s.get('door_pct',0)
    values['door_state'] = 5 if s.get('fault') == 8 else 4 if s.get('fault') == 1 else 0 if door == 0 else 2 if door == 100 else 3 if s.get('state_id') == 2 else 1
    return values


def reference_mapping(protocol):
    result = {}
    for number,(key,address,typ,scale) in enumerate(FIELDS):
        if protocol == 'modbus_tcp':
            result[key] = {'address':address,'type':typ,'scale':scale,'function':4}
        elif protocol == 'bacnet_ip':
            result[key] = {'object_type':2,'instance':number,'property':85,'type':typ,'scale':1}
        else:
            result[key] = {'index':0x2100+number,'subindex':0,'type':typ,'scale':scale}
    if protocol == 'canopen_lift':
        result['position_mm'] = {'index':0x6383,'subindex':1,'type':'u32','scale':1}
        result['speed_mm_s'] = {'index':0x6433,'subindex':0,'type':'i32','scale':1}
        result['load_pct'] = {'index':0x6480,'subindex':1,'type':'u16','scale':.1}
    return result


def normalize(values, config):
    metrics = {}
    for key in ['floor','target','position_mm','speed_mm_s','door_pct','load_pct','trips','fault','moving','direction']:
        if key in values:
            value = values[key]
            if not isinstance(value,(int,float)) or not math.isfinite(value):
                continue
            if key == 'moving': value = bool(value)
            elif key not in {'door_pct','load_pct'}: value = round(value)
            if key in {'floor','target'} and config.get('floors'):
                value=config['floors'].get(str(value))
                if value is None:continue
            if key in {'door_pct','load_pct'} and not 0 <= value <= (100 if key=='door_pct' else 200): continue
            limits={'floor':(0,32767),'target':(0,32767),'position_mm':(-1000000,2000000),'speed_mm_s':(-30000,30000),'trips':(0,2**config.get('counter_bits',32)-1)}
            if key in limits and not limits[key][0]<=value<=limits[key][1]:continue
            if key == 'direction' and value not in {-1,0,1}: continue
            if key == 'floor' and value < 0: continue
            metrics[key] = value
    if 'state_id' in values:
        n = int(values['state_id'])
        if 0 <= n < len(STATES): metrics['state'] = STATES[n]
    if values.get('running') == 0: metrics['state'] = 'GESTOPPT'
    elif values.get('paused'): metrics['state'] = 'PAUSE'
    if 'door_state' in values:
        n = int(values['door_state'])
        state = DOORS[n] if 0 <= n < len(DOORS) else 'unknown'
        metrics['doors'] = [{'side':'A','state':state, **({'open_pct':metrics['door_pct']} if 'door_pct' in metrics else {})}]
    if 'moving' in metrics and 'state' not in metrics:
        metrics['state'] = 'FAHRT' if metrics['moving'] else 'BEREIT'
    for key,name in [('up','calls_up'),('down','calls_down'),('car','calls_car')]:
        if key in values: metrics[name] = [f for f in range(16) if int(values[key]) & (1<<f)]
    if 'trips' in metrics:
        metrics['counter_bits'] = config.get('counter_bits',32)
        metrics['trips_resolution'] = config.get('trips_resolution',1)
        metrics['counter_epoch'] = str(int(values.get('epoch',0)))
    return metrics


def validate_acquisition(c):
    allowed = {'kind','protocol','host','port','unit','device_instance','can_interface','node','can_mode','profile','revision','mapping','floors','poll_ms','stale_ms','counter_bits','trips_resolution','test_fault'}
    if not isinstance(c,dict) or set(c)-allowed: raise ValueError('Unbekannte Erfassungseinstellung')
    if c.get('kind') not in {'simulated','physical'}: raise ValueError('Ungültige Quelle')
    if c.get('protocol') not in {'direct','modbus_tcp','bacnet_ip','canopen_lift'}: raise ValueError('Ungültiges Protokoll')
    if c['kind']=='physical' and c['protocol']=='direct': raise ValueError('Reale Quelle benötigt einen Protokolladapter')
    if c['kind']=='physical' and c.get('test_fault','none')!='none': raise ValueError('Fehlerinjektion nur bei Emulatoren')
    if c.get('test_fault','none') not in {'none','offline','frozen','invalid'}: raise ValueError('Ungültiger Protokolltest')
    if c.get('can_mode','sdo') not in {'sdo','passive'}: raise ValueError('Ungültiger CAN-Lesemodus')
    required={'kind','protocol','host','port','unit','node','can_interface','profile','revision','poll_ms','stale_ms'}
    if not required.issubset(c):raise ValueError('Unvollständige Erfassungskonfiguration')
    for key,lo,hi in [('port',1,65535),('unit',0,247),('node',1,127),('poll_ms',100,60000),('stale_ms',100,3600000),('device_instance',0,4194302),('trips_resolution',1,1000000)]:
        if key in c and (type(c[key]) is not int or not lo<=c[key]<=hi): raise ValueError('Ungültiger Wert: '+key)
    if c.get('counter_bits',32) not in {16,32}: raise ValueError('Zählerbreite muss 16 oder 32 sein')
    for key,maximum in [('host',253),('can_interface',15),('profile',80),('revision',40)]:
        if key in c and (not isinstance(c[key],str) or not 1<=len(c[key])<=maximum or any(ord(x)<32 for x in c[key])): raise ValueError('Ungültiger Text: '+key)
    if 'can_interface' in c:
        import re
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,15}',c['can_interface']): raise ValueError('Ungültige CAN-Schnittstelle')
    if type(c.get('floors',{})) is not dict or len(c.get('floors',{}))>256: raise ValueError('Ungültige Etagentabelle')
    if any(not isinstance(k,str) or type(v) is not int or not 0<=v<=32767 for k,v in c.get('floors',{}).items()): raise ValueError('Ungültige Etagenzuordnung')
    mapping = c.get('mapping',{})
    if type(mapping) is not dict or len(mapping)>32: raise ValueError('Ungültiges Datenpunktprofil')
    if c['kind']=='physical' and not mapping: raise ValueError('Reale Quelle benötigt ein geprüftes Datenpunktprofil')
    for name,p in mapping.items():
        if name not in {x[0] for x in FIELDS} or not isinstance(p,dict): raise ValueError('Unbekannter Datenpunkt')
        if set(p)-{'address','function','index','subindex','object_type','instance','property','array_index','type','scale','offset','word_swap','invalid','enum','mask','pdo_id','byte','little_endian'}: raise ValueError('Unbekannte Zuordnungsoption')
        if p.get('type','u16') not in FORMATS: raise ValueError('Ungültiger Datentyp')
        for key in ['scale','offset']:
            if key in p and (type(p[key]) not in {int,float} or not math.isfinite(p[key]) or abs(p[key])>1e9): raise ValueError('Ungültige Skalierung')
        for key,maximum in [('address',65535),('index',65535),('subindex',255),('object_type',1023),('instance',4194303),('property',4194303),('array_index',65535),('mask',4294967295),('pdo_id',2047),('byte',7)]:
            if key in p and (type(p[key]) is not int or not 0<=p[key]<=maximum): raise ValueError('Ungültige Adresse')
        if p.get('function',4) not in {1,2,3,4}: raise ValueError('Nur lesende Modbus-Funktionen zulässig')
        if c['protocol']=='modbus_tcp' and ('address' not in p or p['address']+struct.calcsize(FORMATS[p.get('type','u16')])//2>65536):raise ValueError('Ungültiger Registerbereich')
        if c['protocol']=='bacnet_ip' and 'instance' not in p:raise ValueError('BACnet-Objektinstanz fehlt')
        if c['protocol']=='canopen_lift' and (('pdo_id' not in p) if c.get('can_mode')=='passive' else ('index' not in p)):raise ValueError('CAN-Zuordnung fehlt')
        if 'pdo_id' in p and p.get('byte',0)+struct.calcsize(FORMATS[p.get('type','u16')])>8:raise ValueError('PDO-Wert überschreitet Nutzdaten')
        if 'enum' in p and (not isinstance(p['enum'],dict) or len(p['enum'])>256 or any(type(v) not in {int,float} or not math.isfinite(v) for v in p['enum'].values())): raise ValueError('Ungültige Zustandszuordnung')


def convert(value, p):
    if value == p.get('invalid',object()): raise ValueError('Ungültiger Quellwert')
    if 'mask' in p: value = int(value) & p['mask']
    if 'enum' in p:
        value = p['enum'].get(str(int(value)))
        if value is None: raise ValueError('Unbekannter Zustandswert')
    value = value*p.get('scale',1)+p.get('offset',0)
    if not math.isfinite(value): raise ValueError('Ungültiger Messwert')
    return value
