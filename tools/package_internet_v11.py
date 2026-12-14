from pathlib import Path
import hashlib,json,shutil,zipfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/software_v11';TEST=ROOT/'tmp/internet_v11';APP=OUT/'ELENA-Konfiguration';assert (APP/'ELENA-Konfiguration.exe').exists()
shutil.copytree(OUT/'firmware',APP/'_internal/firmware_bins',dirs_exist_ok=True)
for source,dest in [(ROOT/'docs/SOFTWARE_V11.md','Technische_Dokumentation.md'),(ROOT/'webzentrale/docs/INTERNET_TELEFONIE_V11.md','Einrichtung_Webzentrale.md'),(ROOT/'LICENSE','LICENSE'),(ROOT/'COPYRIGHT.md','COPYRIGHT.md'),(ROOT/'THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md')]:shutil.copy2(source,OUT/dest)
doc=OUT/'Technische_Dokumentation.md';doc.write_text(doc.read_text(encoding='utf-8').replace('../webzentrale/docs/INTERNET_TELEFONIE_V11.md','Einrichtung_Webzentrale.md'),encoding='utf-8')
server=OUT/'Server';server.mkdir(exist_ok=True)
for name in ['cloud_voice.py','service_trunk.py','service_trunk.example.json']:
 shutil.copy2(ROOT/'webzentrale/deploy'/name,server/name)
shutil.copy2(ROOT/'webzentrale/compose.service.yaml',server/'compose.service.yaml')
shutil.copy2(ROOT/'webzentrale/docs/DEPLOYMENT_STATUS.md',server/'Bereitstellungsstand.md')
results=OUT/'Pruefungen';results.mkdir(exist_ok=True)
for source in (TEST/'internet-integration.json',TEST/'backend-tests.xml',TEST/'browser-tests.log',TEST/'deployment.json',ROOT/'tmp/software_v10_tests/report.json',TEST/'sip-report.json'):
 if source.exists():shutil.copy2(source,results/source.name)
assert json.loads((TEST/'internet-integration.json').read_text())['success']
assert json.loads((ROOT/'tmp/software_v10_tests/report.json').read_text())['success']
assert json.loads((TEST/'deployment.json').read_text())['success']
assert '3 succeeded' in (OUT/'Firmware_Build.log').read_text(errors='replace')
for suite in ET.parse(TEST/'backend-tests.xml').getroot().iter('testsuite'):
 assert int(suite.get('failures','0'))==0 and int(suite.get('errors','0'))==0
assert '2 passed' in (TEST/'browser-tests.log').read_text(errors='replace')
(OUT/'README.txt').write_text('''ELENA Labor V0.11.0

Windows: Ordner ELENA-Konfiguration ÃƒÂ¶ffnen, ELENA-Konfiguration.exe starten.
Firmware fÃƒÂ¼r Zentrale, Fahrkorb und Maschinenraum liegt unter firmware/.
Das Programm enthÃƒÂ¤lt dieselben Firmwaredateien fÃƒÂ¼r den USB-Flashdialog.

ELENA ÃƒÂ¼ber Internet:
1. Im Portal ein ELENA-GerÃƒÂ¤t mit achtstelliger P100-ID anlegen.
2. Sprachverbindung ELENA ÃƒÂ¼ber Internet auswÃƒÂ¤hlen und GerÃƒÂ¤tezugang speichern.
3. GerÃƒÂ¤tezugang im Windows-Programm importieren, WLAN/Netzwerk und RTC setzen.
4. Speichern und neu starten. Status voice.ready prÃƒÂ¼fen.
5. PersÃƒÂ¶nliches Browsertelefon verbinden und Notruf/Kontrollruf/RÃƒÂ¼ckruf testen.
Am Router sind fÃƒÂ¼r diesen Weg keine VPN-Einstellungen oder Portfreigaben nÃƒÂ¶tig.

Alternative VoIP-Telefonanlage:
Profil VoIP-Telefonanlage, Registrar/Domain, Benutzer/Auth-Name, Passwort und
Rufziel konfigurieren. UDP/TCP/TLS, PCMA und RTP. FÃƒÂ¼r TLS CA importieren.
SRTP im ESP32-TK-Profil, IPv6 und beliebige Anbieter-Sonderfunktionen sind
nicht implementiert. Web-TK benÃƒÂ¶tigt einen passenden SBC/Medienrelay fÃƒÂ¼r NAT.
FÃƒÂ¼r reine Sprachziele ohne P100 kann P100 deaktiviert werden.

Servicerufnummer: Anbieteranschluss am Server erforderlich; anschlieÃƒÅ¸end
Administration > Servicerufnummern und Operatoren zuordnen. Eine echte Nummer
und Anbieter-Zugangsdaten sind in diesem Paket nicht enthalten.
Generatoren und eine Vorlage fÃ¼r den Server liegen im Ordner Server/.

Anleitungen und PrÃƒÂ¼fergebnisse liegen neben diesem Dokument.
Hardwareaudio/AEC, reale Headsets und lÃƒÂ¤ngerer Standortbetrieb sind noch
praktisch abzunehmen. Keine automatische Produktivfreigabe durch Softwaretests.
''',encoding='utf-8')
manifest={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*') if p.is_file() and p.name!='SHA256.json'}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
archive=ROOT/'output/ELENA_Labor_V011.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in OUT.rglob('*'):
  if p.is_file():z.write(p,'ELENA_Labor_V011/'+p.relative_to(OUT).as_posix())
report={'archive':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'files':len(manifest)}
(TEST/'release.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
