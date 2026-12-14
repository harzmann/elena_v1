"""Bounded credential import and explicit, TLS-verified device identity check."""
import json,re,ssl,uuid,urllib.request,urllib.error
from pathlib import Path

def credentials(path):
    raw=Path(path).read_bytes()
    if len(raw)>16384:raise ValueError('Gerätezugang ist zu groß.')
    def unique(pairs):
        value={}
        for key,item in pairs:
            if key in value:raise ValueError('Doppeltes Feld im Gerätezugang.')
            value[key]=item
        return value
    data=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique)
    identity=str(uuid.UUID(data['device_id']));token=data.get('device_token',data.get('device_token_once',''))
    if not isinstance(token,str) or not re.fullmatch(r'[A-Za-z0-9._~-]{32,96}',token):raise ValueError('Ungültiger Gerätetoken.')
    return identity,token

def check_access(host,identity,token):
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]{0,93}[A-Za-z0-9])?',host):raise ValueError('HTTPS-Hostname ohne Pfad oder Port eingeben.')
    identity=str(uuid.UUID(identity))
    if not re.fullmatch(r'[A-Za-z0-9._~-]{32,96}',token):raise ValueError('Gerätetoken importieren oder erneut eintragen; gespeicherte Tokens werden nicht zurückgelesen.')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()),NoRedirect())
    request=urllib.request.Request('https://'+host+'/api/v1/ingest/identity',headers={'Authorization':'Bearer '+token,'X-ELENA-Device-Id':identity})
    try:
        with opener.open(request,timeout=10) as response:
            raw=response.read(1025)
            if len(raw)>1024:raise ValueError('Antwort der Webzentrale ist zu groß.')
            result=json.loads(raw)
    except urllib.error.HTTPError as error:raise ValueError('ELENA-Zugangsprüfung: HTTP '+str(error.code)) from None
    if result.get('device_id')!=identity:raise ValueError('Token und Geräte-ID gehören nicht zusammen.')
    if result.get('kind')!='elena':raise ValueError('Für die Zentrale einen eigenen Gerätezugang vom Typ ELENA verwenden.')
    return 'ELENA-Gerätezugang bestätigt. WLAN/TLS am ESP32 separat prüfen.'


# The access file is a one-way envelope: credentials enter configuration and never become a read-back export.
def configuration(path):
    """Import only supported settings. Device secrets are never exported back."""
    identity, token = credentials(path)
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    result = dict(elena_device_id=identity, elena_token=token)
    host = data.get('elena_host')
    if host is not None:
        if not isinstance(host, str) or not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]{0,93}[A-Za-z0-9])?',host):
            raise ValueError('Ungültiger ELENA-Hostname in der Zugangsdatei.')
        result['elena_host'] = host
    if data.get('sip_profile') == 'elena_cloud':
        if not re.fullmatch(r'[0-9]{8}', data.get('p100_id','')):
            raise ValueError('ELENA-Internettelefonie benötigt eine achtstellige P100-Kennung.')
        result.update(sip_profile='elena_cloud', p100_id=data['p100_id'])
    return result
