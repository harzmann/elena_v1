"""Copyright (c) 2026 Jörg Harzmann. USB service WLAN setup and constrained configuration.

NetworkManager owns WPA2, DHCP and optional upstream sharing. The unprivileged UI queues validated requests for a fixed-purpose root helper.
"""
import argparse
import configparser
import getpass
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time

DEFAULT_PASSWORD = 'elena123'
PROFILE = 'elena-service-ap'
PROFILE_ID = 'e77ac5f2-340a-4f34-9919-917a09bb3afe'
_cache = None
_expires = 0
_lock = threading.Lock()


def ap_capability(interface):
    """Require both kernel nl80211 and NetworkManager to expose AP mode."""
    net = Path('/sys/class/net')/interface
    phy = (net/'phy80211').resolve().name
    info = command(['iw','phy',phy,'info'],10)
    modes = info.split('Supported interface modes:',1)
    supported = bool(len(modes)==2 and re.search(r'^\s*\* AP\s*$',modes[1].split('Band ',1)[0],re.M))
    nm = command(['nmcli','-g','WIFI-PROPERTIES.AP','device','show',interface],10)
    return supported and nm == 'yes'


def command(args, timeout=5):
    # systemd's unprivileged PATH may omit /usr/sbin (iw and ip on Debian).
    executable=shutil.which(args[0])
    if executable is None and '/' not in args[0]:
        executable=next((str(Path(base)/args[0]) for base in ('/usr/sbin','/sbin','/usr/bin','/bin') if (Path(base)/args[0]).is_file()),None)
    result = subprocess.run([executable or args[0],*args[1:]],capture_output=True,text=True,timeout=timeout,
                            env={**os.environ,'LC_ALL':'C'})
    if result.returncode:
        raise ValueError('Systemprüfung fehlgeschlagen: '+args[0]+'; Installation/Treiber prüfen')
    return result.stdout.strip()


def status():
    global _cache, _expires
    with _lock:
        if _cache is not None and time.monotonic() < _expires:
            return _cache
        devices = []
        for path in Path('/sys/class/net').glob('*'):
            if not (path/'wireless').exists():
                continue
            driver = (path/'device/driver').resolve().name
            try:
                capable = ap_capability(path.name)
            except (ValueError,subprocess.TimeoutExpired,OSError):
                capable = None
            devices.append(dict(interface=path.name,driver=driver,rt3070_candidate=driver=='rt2800usb',
                                lm816_candidate=driver in ('8188eu','rtl8188eu'),ap_supported=capable))
        result = dict(devices=devices,active=False,ssid='ELENA-Service',address='192.168.77.1/24',channel=6,error='')
        if not shutil.which('nmcli'):
            result['error'] = 'NetworkManager/nmcli fehlt; Service-AP noch nicht eingerichtet'
        else:
            try:
                active = command(['nmcli','-g','UUID','connection','show','--active'],10)
                values = command(['nmcli','--escape','no','-g','802-11-wireless.ssid,ipv4.addresses,802-11-wireless.channel',
                                  'connection','show','uuid',PROFILE_ID],10).splitlines()
                result.update(active=PROFILE_ID in active.splitlines(),
                              ssid=values[0] if values else '',address=values[1] if len(values)>1 else '',channel=int(values[2]) if len(values)>2 else 6)
            except (ValueError,subprocess.TimeoutExpired,OSError):
                result['error'] = 'Service-AP nicht eingerichtet oder NetworkManager nicht erreichbar'
        _cache = result
        _expires = time.monotonic()+10
        return result


def profile_text(interface_mac, ssid, password, address, channel):
    if not re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}',interface_mac):
        raise ValueError('Ungültige MAC-Adresse')
    if not re.fullmatch(r'[A-Za-z0-9 _.-]{1,32}',ssid):
        raise ValueError('SSID: 1–32 Zeichen, Buchstaben/Ziffern/Leerzeichen/_.-')
    if not re.fullmatch(r'[A-Za-z0-9!@#$%&*+_.=-]{8,63}',password):
        raise ValueError('WLAN-Passwort: 8–63 Zeichen aus A–Z, a–z, 0–9, !@#$%&*+_.=-')
    ip = ipaddress.IPv4Interface(address)
    private = any(ip.ip in ipaddress.IPv4Network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
    if not private or ip.network.prefixlen != 24 or ip.ip in (ip.network.network_address,ip.network.broadcast_address):
        raise ValueError('Private IPv4-Adresse mit /24 erforderlich')
    if channel not in (1,6,11):
        raise ValueError('Kanal 1, 6 oder 11 wählen')
    config = configparser.ConfigParser(interpolation=None)
    config['connection'] = dict(id=PROFILE,uuid=PROFILE_ID,type='wifi',autoconnect='true')
    config['wifi'] = {'mode':'ap','ssid':ssid,'band':'bg','channel':str(channel),'mac-address':interface_mac}
    config['wifi-security'] = {'key-mgmt':'wpa-psk','proto':'rsn','pairwise':'ccmp','group':'ccmp','psk':password}
    config['ipv4'] = {'method':'shared','address1':str(ip),'never-default':'true'}
    config['ipv6'] = {'method':'disabled'}
    import io
    stream = io.StringIO(); config.write(stream,space_around_delimiters=False)
    return stream.getvalue()


DATA = Path('/var/lib/elena-simulator')
DESTINATION = Path('/etc/NetworkManager/system-connections')/(PROFILE+'.nmconnection')
_queue_lock = threading.Lock()


def validate_request(value):
    if not isinstance(value,dict) or set(value) != {'interface','ssid','password','address','channel','enabled'}:
        raise ValueError('Ungültige WLAN-Einstellungen')
    if not isinstance(value['interface'],str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,32}',value['interface']):
        raise ValueError('Ungültige WLAN-Schnittstelle')
    if type(value['enabled']) is not bool or type(value['channel']) is not int:
        raise ValueError('Ungültiger AP-Status oder Kanal')
    if not all(isinstance(value[k],str) for k in ('ssid','password','address')):
        raise ValueError('Ungültige Texteingabe')
    profile_text('00:11:22:33:44:55',value['ssid'],value['password'] or DEFAULT_PASSWORD,value['address'],value['channel'])
    return dict(value)


def atomic_json(path, value):
    import tempfile
    fd,name=tempfile.mkstemp(prefix='.ap-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:
            json.dump(value,stream);stream.flush();os.fsync(stream.fileno())
        if path.name=='ap-result.json':os.chmod(name,0o644)
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)


def configuration_status(data=DATA):
    result=dict(status())
    result['helper_available']=Path('/etc/systemd/system/elena-service-ap.path').is_file()
    result['operation']={}
    try:
        result['operation']=json.loads((Path(data)/'ap-result.json').read_text())
    except (OSError,ValueError):pass
    result['pending']=(Path(data)/'ap-request.json').exists() or result['operation'].get('state')=='applying'
    return result


def queue_request(value,data=DATA):
    import uuid
    value=validate_request(value)
    if not Path('/etc/systemd/system/elena-service-ap.path').is_file():
        raise ValueError('WLAN-Konfigurationsdienst fehlt; Installationspaket aktualisieren')
    data=Path(data)
    with _queue_lock:
        if configuration_status(data)['pending']:
            raise ValueError('Eine WLAN-Änderung läuft bereits')
        value['id']=uuid.uuid4().hex
        atomic_json(data/'ap-request.json',value)
    return value['id']


def apply_configuration(value):
    """Only our fixed UUID may change; Ethernet and other profiles are untouched."""
    net=Path('/sys/class/net')/value['interface']
    if not (net/'wireless').exists() or not ap_capability(value['interface']):
        raise ValueError('Schnittstelle unterstützt keinen bestätigten AP-Modus')
    if not value['enabled']:
        command(['nmcli','connection','modify','uuid',PROFILE_ID,'connection.autoconnect','no'])
        if PROFILE_ID in command(['nmcli','-g','UUID','connection','show','--active']).splitlines():
            command(['nmcli','--wait','15','connection','down','uuid',PROFILE_ID],20)
        return
    network=ipaddress.IPv4Interface(value['address']).network
    for route in json.loads(command(['ip','-j','-4','route','show'])):
        if route.get('dst','default')!='default' and route.get('dev')!=value['interface']:
            if network.overlaps(ipaddress.IPv4Network(route['dst'],strict=False)):
                raise ValueError('AP-Netz überlappt eine vorhandene Route')
    if DESTINATION.is_symlink():raise ValueError('Unsicheres Profilziel')
    old=DESTINATION.read_text() if DESTINATION.exists() else None
    if old:
        config=configparser.ConfigParser(interpolation=None);config.read_string(old)
        if config.get('connection','uuid',fallback='')!=PROFILE_ID:raise ValueError('Fremdes Profilziel')
    password=value['password'] or (config.get('wifi-security','psk') if old else DEFAULT_PASSWORD)
    text=profile_text((net/'address').read_text().strip(),value['ssid'],password,value['address'],value['channel'])
    # No hardware binding: either supported USB stick may be used on next boot.
    text='\n'.join(line for line in text.splitlines() if not line.startswith('mac-address='))+'\n'
    import tempfile
    def write_profile(content):
        fd,name=tempfile.mkstemp(prefix='.elena-ap-',dir=DESTINATION.parent)
        try:
            with os.fdopen(fd,'w') as stream:stream.write(content);stream.flush();os.fsync(stream.fileno())
            os.replace(name,DESTINATION)
        finally:
            if os.path.exists(name):os.unlink(name)
    write_profile(text)
    try:
        command(['nmcli','connection','load',str(DESTINATION)])
        command(['nmcli','--wait','20','connection','up','uuid',PROFILE_ID,'ifname',value['interface']],25)
    except Exception:
        if old:
            write_profile(old)
            command(['nmcli','connection','load',str(DESTINATION)])
            command(['nmcli','--wait','20','connection','up','uuid',PROFILE_ID,'ifname',value['interface']],25)
        else:
            DESTINATION.unlink(missing_ok=True)
            command(['nmcli','connection','delete','uuid',PROFILE_ID])
        raise


def process_request(data=DATA):
    import stat
    # Open a bounded regular file without following links from the service user.
    path=Path(data)/'ap-request.json'
    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:return
    identifier=''
    try:
        with os.fdopen(fd,'rb') as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size>4096:raise ValueError('Ungültige Auftragsdatei')
            value=json.loads(stream.read(4097))
        identifier=value.pop('id')
        if not isinstance(identifier,str) or not re.fullmatch('[a-f0-9]{32}',identifier):raise ValueError('Ungültige Auftragskennung')
        value=validate_request(value)
        atomic_json(Path(data)/'ap-result.json',dict(id=identifier,state='applying',message='WLAN wird umgestellt'))
        path.unlink()
        time.sleep(2) # HTTP acknowledgement precedes disconnecting the AP client.
        apply_configuration(value)
        result=dict(id=identifier,state='done',message='WLAN-Konfiguration übernommen')
    except Exception:
        # Never return command output, request contents or secrets to the API/log.
        path.unlink(missing_ok=True)
        result=dict(id=identifier,state='error',message='WLAN-Änderung fehlgeschlagen; Dongle, AP-Unterstützung und Netz prüfen')
    atomic_json(Path(data)/'ap-result.json',result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--process-request',action='store_true')
    parser.add_argument('--interface')
    parser.add_argument('--ssid',default='ELENA-Service')
    parser.add_argument('--address',default='192.168.77.1/24')
    parser.add_argument('--channel',type=int,default=6)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--disable',action='store_true')
    args = parser.parse_args()
    if args.process_request:
        from verify_release import verify
        verify(Path(__file__).resolve().parent)
        if os.geteuid()!=0:raise SystemExit('Root erforderlich')
        process_request();return
    if not args.interface or not re.fullmatch(r'[A-Za-z0-9_.-]{1,32}',args.interface):
        raise SystemExit('Ungültige Schnittstelle')
    net = Path('/sys/class/net')/args.interface
    if not (net/'wireless').exists():
        raise SystemExit('WLAN-Dongle nicht vorhanden')
    driver = (net/'device/driver').resolve().name
    capability = ap_capability(args.interface)
    print('Schnittstelle:',args.interface,'Treiber:',driver,'AP:',capability)
    if not capability:
        raise SystemExit('AP-Unterstützung nicht bestätigt')
    if not args.apply and not args.disable:
        print('Nur geprüft. Einrichtung mit --apply; Abschalten mit --disable.')
        return
    if args.apply and args.disable:
        raise SystemExit('--apply und --disable schließen sich aus')
    root = Path(__file__).resolve().parent
    if (root.parent/'tools/provenance_gate.py').is_file():
        import sys
        sys.path.insert(0,str(root.parent/'tools'))
        from provenance_gate import require_provenance
        require_provenance(root.parent,'deploy')
        raise SystemExit('AP-Einrichtung nur aus dem geprüften installierten Paket')
    from verify_release import verify
    verify(root)
    if os.geteuid() != 0:
        raise SystemExit('Einrichtung mit sudo starten')
    if args.disable:
        command(['nmcli','connection','modify','uuid',PROFILE_ID,'connection.autoconnect','no'])
        command(['nmcli','--wait','15','connection','down','uuid',PROFILE_ID],20)
        print('Service-AP deaktiviert.')
        return
    network = ipaddress.IPv4Interface(args.address).network
    routes = json.loads(command(['ip','-j','-4','route','show']))
    for route in routes:
        if route.get('dst','default') != 'default' and route.get('dev') != args.interface:
            if network.overlaps(ipaddress.IPv4Network(route['dst'],strict=False)):
                raise SystemExit('AP-Netz überlappt eine vorhandene Route; --address ändern')
    password = getpass.getpass('Neues Service-WLAN-Passwort: ')
    if password != getpass.getpass('WLAN-Passwort wiederholen: '):
        raise SystemExit('Passwörter stimmen nicht überein')
    text = profile_text((net/'address').read_text().strip(),args.ssid,password,args.address,args.channel)
    destination = Path('/etc/NetworkManager/system-connections')/(PROFILE+'.nmconnection')
    if destination.is_symlink():
        raise SystemExit('Unsicheres Profilziel')
    if destination.exists():
        old = configparser.ConfigParser(interpolation=None);old.read(destination)
        if old.get('connection','uuid',fallback='') != PROFILE_ID:
            raise SystemExit('Profil gehört nicht zum Service-AP')
        backup = destination.with_suffix('.previous')
        if backup.is_symlink():
            raise SystemExit('Unsicheres Sicherungsziel')
        fd = os.open(backup,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(fd,'w') as stream:
            os.fchmod(stream.fileno(),0o600);stream.write(destination.read_text())
    temporary = destination.with_suffix('.pending')
    fd = os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as stream:
        stream.write(text);stream.flush();os.fsync(stream.fileno())
    temporary.replace(destination)
    command(['nmcli','connection','load',str(destination)])
    command(['nmcli','--wait','20','connection','up','uuid',PROFILE_ID,'ifname',args.interface],25)
    print('Service-AP eingerichtet:',args.ssid,'Web: http://'+str(ipaddress.IPv4Interface(args.address).ip)+':8080')


if __name__ == '__main__':
    main()
