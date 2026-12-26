/* Copyright (c) 2026 Jörg Harzmann. ELENA browser rendering; no plant simulation here. */
'use strict';
const $ = id => document.getElementById(id);
let state = null, page = 'simulator', pending = false, configLoaded = false, requestActive = false, rebootPending = false, awaitingReboot = false;
const titles = {simulator:'Aufzugslabor', configuration:'Konfiguration', diagnostics:'Diagnose', access:'Servicezugang'};
const text = (id, value) => { $(id).textContent = String(value ?? '—'); };
const bytes = n => `${(Number(n || 0) / 1024).toFixed(1)} KiB`;
const yes = value => value ? 'Ja' : 'Nein';
function notice(message) { text('notice', message); $('notice').hidden = !message; }
async function api(path, value) {
  const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 6000);
  try {
    const response = await fetch(path, {cache:'no-store', credentials:'same-origin', signal:controller.signal,
      ...(value === undefined ? {} : {method:'POST', headers:{'Content-Type':'application/json','X-ELENA-UI':'1'}, body:JSON.stringify(value)})});
    const result = await response.json();
    if (!response.ok || result.ok === false) {const error=new Error(result.error || `HTTP ${response.status}`);error.status=response.status;throw error;}
    return result;
  } finally { clearTimeout(timer); }
}
function locks() {
  const blocked = pending || !state || state.busy || Date.now() - state.received > 2500;
  document.querySelectorAll('[data-mutation], [data-settings], #config-controls').forEach(el => {el.disabled = blocked;});
  const sim = state?.lift_simulator;
  $('sim-controls').disabled = blocked || !sim?.enabled || sim.notruf_active;
  document.querySelectorAll('[data-sim]').forEach(button => {
    const cmd = Number(button.dataset.sim), hold = sim?.notruf_hold;
    button.disabled = blocked || !sim?.enabled || sim.notruf_active || (hold && ![1,3].includes(cmd)) || (!sim.time_ready && cmd !== 1);
  });
  $('inject').disabled = blocked || !sim?.enabled || !sim.time_ready || sim.notruf_active || sim.notruf_hold;
}
async function perform(action, message = '') {
  if (pending) return; pending = true; locks();
  try {const result = await action(); if (result?.requires_reboot) {rebootPending = true; $('restart-panel').hidden = false;} if(message)notice(message); return result;}
  catch(error) {notice(error.name === 'AbortError' ? 'Zeitüberschreitung. Den aktuellen Gerätestatus vor einem erneuten Auftrag prüfen.' : error.message);}
  finally {pending = false; locks();}
}
function command(action, extra = {}) {return perform(() => api('/api/command', {action, ...extra}));}
function simulator(cmd) {return command('simulator', {command:Number(cmd)});}
for (let floor = 4; floor >= 0; floor--) {
  const label = document.createElement('span'); label.id = `floor-${floor}`; label.textContent = floor === 0 ? 'EG' : `0${floor}`; $('floors').append(label);
  const call = document.createElement('button'); call.textContent = '●'; call.dataset.sim = String(5+floor); call.title = `Etage ${floor} rufen`; call.setAttribute('aria-label',call.title); call.id = `call-${floor}`; $('floor-calls').append(call);
}
for (let floor = 0; floor < 5; floor++) {const button = document.createElement('button'); button.textContent = floor === 0 ? 'EG' : `0${floor}`; button.dataset.sim = String(5+floor); $('floor-buttons').append(button);}
document.querySelectorAll('[data-sim]').forEach(button => button.addEventListener('click', () => simulator(button.dataset.sim)));
$('inject').addEventListener('click', () => simulator($('fault').value));

const groups = [
  ['WLAN & Netzwerk', [
    ['ssid','Betriebs-WLAN (SSID)','text'], ['wifi_password','WLAN-Passwort','password'],
    ['ip_mode','IP-Vergabe',{dhcp:'DHCP',static:'Statische Adresse'}], ['static_ip','Statische IPv4-Adresse','text'],
    ['netmask','Netzmaske','text'], ['gateway','Gateway (0.0.0.0 = keines)','text'], ['dns','DNS-Server','text'],
    ['link_key','Sprechstellen-Schlüssel (64 Hex-Zeichen)','password'], ['station_port','Sprechstellen-Port','number']]],
  ['Aufzugssimulator', [
    ['simulator_enabled','Simulator aktivieren','checkbox'], ['simulator_autostart','Nach Neustart automatisch starten','checkbox'],
    ['simulator_mode','Betriebsart',{'0':'Normal','1':'Demo','2':'Manuell'}]]],
  ['ELENA-Telemetrie', [
    ['elena_enabled','ELENA-Übertragung aktivieren','checkbox'], ['elena_host','ELENA-Hostname','text'],
    ['elena_device_id','ELENA-Geräte-ID (UUID)','text'], ['elena_token','Gerätetoken','password'], ['elena_interval_s','Statusintervall (Sekunden)','number']]],
  ['Sprache & SIP', [
    ['sip_profile','Sprachprofil',{lab_v09:'Labor V09',standard_vpn:'Standard SIP über VPN',elena_cloud:'ELENA Cloud',sip_account:'SIP-Konto'}],
    ['p100_id','P100-Anlagenkennung (8 Ziffern)','text'], ['pc_ip','PC / SIP-Gegenstelle (IPv4)','text'],
    ['sip_port','Lokaler SIP-Port','number'], ['pc_sip_port','SIP-Port der Gegenstelle','number'], ['rtp_port','Lokaler RTP-Port','number'],
    ['sip_registrar','SIP-Registrar','text'], ['sip_domain','SIP-Domain','text'], ['sip_user','SIP-Benutzer','text'],
    ['sip_auth_user','SIP-Anmeldekennung','text'], ['sip_password','SIP-Passwort','password'], ['sip_target','SIP-Rufziel','text'],
    ['sip_transport','SIP-Transport',{udp:'UDP',tcp:'TCP',tls:'TLS'}], ['sip_server_port','Registrar-Port','number'],
    ['sip_proxy','SIP-Proxy','text'], ['sip_proxy_port','Proxy-Port','number'], ['sip_register_s','Registrierung (Sekunden)','number'],
    ['sip_stun','STUN-Server','text'], ['sip_stun_port','STUN-Port','number'], ['sip_p100','P100 verwenden','checkbox'],
    ['sip_tls_ca','Vertrauenswürdiges SIP-TLS-CA-Zertifikat','secretarea'], ['duplex_mode','Duplexmodus',{half:'Halbduplex / PTT',full:'Vollduplex mit AEC'}],
    ['aec_enabled','Echoauslöschung aktivieren','checkbox'], ['aec_ref_lead_ms','AEC-Referenzvorlauf (ms)','number'],
    ['tone_ms','DTMF-Tondauer (ms)','number'], ['gap_ms','DTMF-Pause (ms)','number'], ['max_call_s','Maximale Gesprächsdauer (Sekunden)','number'],
    ['test_interval_min','Testrufintervall (Minuten, 0 = aus)','number'], ['sender_start','P100-Sender startet','checkbox']]]
];
const configInputs = [];
for (const [title, fields] of groups) {
  const section = document.createElement('section');section.className = 'settings-group';
  const heading = document.createElement('h3');heading.textContent = title;section.append(heading);
  const grid = document.createElement('div');grid.className = 'form-grid';section.append(grid);
  for (const [key,labelText,type] of fields) {
    const label = document.createElement('label'), caption = document.createElement('span');caption.textContent = labelText;
    const input = document.createElement(typeof type === 'object' ? 'select' : type === 'secretarea' ? 'textarea' : 'input');
    if(typeof type === 'object') {for(const [value,title] of Object.entries(type)){const option=document.createElement('option');option.value=value;option.textContent=title;input.append(option);}}
    else if(type !== 'secretarea') input.type = type;
    if(type==='checkbox')label.className='checkbox';
    input.id=`cfg-${key}`;input.name=key;
    if(type==='password'||type==='secretarea'){input.autocomplete='new-password';input.placeholder='Leer = beibehalten';}
    if(type==='number')input.step='1';
    if(type==='password')input.maxLength=key==='link_key'?64:key==='elena_token'?96:97;
    if(type==='secretarea')input.maxLength=4095;
    label.append(caption,input);grid.append(label);configInputs.push({key,input,type});
  }
  $('config-fields').append(section);
}
async function loadConfig() {
  const result = await api('/api/config');
  for(const {key,input,type} of configInputs){const value=result.config[key];if(type==='checkbox')input.checked=!!value;else if(type==='password'||type==='secretarea')input.value='';else input.value=value??'';}
  configLoaded=true;rebootPending ||= result.requires_reboot;$('restart-panel').hidden=!rebootPending;
}
$('config-form').addEventListener('submit', event => {event.preventDefault();const config={};
  for(const {key,input,type} of configInputs){if((type==='password'||type==='secretarea')&&!input.value)continue;config[key]=type==='checkbox'?input.checked:type==='number'||key==='simulator_mode'?Number(input.value):input.value;}
  perform(async()=>{const result=await api('/api/config',{config});configInputs.filter(v=>v.type==='password'||v.type==='secretarea').forEach(v=>{v.input.value='';});return result;},'Konfiguration gespeichert. Nach einem Neustart wirksam.');
});
$('reload-config').addEventListener('click',()=>perform(loadConfig,'Gespeicherte Konfiguration geladen.'));
function navigate(next) {
  if(!titles[next])return;page=next;
  document.querySelectorAll('.page').forEach(section=>{section.hidden=section.id!==page;});
  document.querySelectorAll('nav button').forEach(button=>button.classList.toggle('selected',button.dataset.page===page));text('page-title',titles[page]);
  if(page==='configuration'&&!configLoaded)perform(loadConfig);
  if(state)renderDiagnostics(state);
}
document.querySelectorAll('[data-page]').forEach(button=>button.addEventListener('click',()=>navigate(button.dataset.page)));
$('configure-sim').addEventListener('click',event=>{event.preventDefault();navigate('configuration');});
$('wifi-scan').addEventListener('click',()=>command('wifi_diagnose'));
$('set-time').addEventListener('click',()=>perform(()=>api('/api/command',{action:'time_set',epoch_utc:Math.floor(Date.now()/1000)}),'RTC-Zeitauftrag angenommen. Zeitstatus prüfen.'));
$('reboot').addEventListener('click',()=>perform(async()=>{const result=await api('/api/command',{action:'reboot'});awaitingReboot=true;rebootPending=false;configLoaded=false;return result;},'Neustart angefordert. Die Verbindung wird nach dem Start erneut aufgebaut.'));
$('ap-form').addEventListener('submit',event=>{event.preventDefault();perform(async()=>{const result=await api('/api/service-ap/config',{ssid:$('ap-ssid').value,password:$('ap-password').value});$('ap-password').value='';return result;},'Service-AP gespeichert. Nach Neustart mit dem neuen WLAN verbinden.');});
$('password-form').addEventListener('submit',event=>{event.preventDefault();if($('new-password').value!==$('repeat-password').value){notice('Die neuen Webpasswörter stimmen nicht überein.');return;}
  perform(async()=>{const result=await api('/api/account/password',{current_password:$('current-password').value,password:$('new-password').value});$('password-form').reset();return result;},'Webpasswort geändert. Bei der nächsten Anmeldung das neue Passwort verwenden.');
});
function renderDiagnostics(s) {
  if(page!=='diagnostics')return;
  const n=s.network,v=s.voice,h=s.hardware,m=s.memory,e=s.elena;
  const cards=[['Betriebs-WLAN',[['Verbunden',yes(n.connected)],['SSID',n.ssid],['Adresse',n.ip],['Signal',`${n.rssi} dBm`],['Kanal',n.channel],['Trennungen',n.disconnects],['Letzter Grund',n.last_disconnect_reason]]],
    ['Sprache & Sprechstellen',[['Sprachweg bereit',yes(v.ready)],['Fahrkorb online',yes(v.fahrkorb_online)],['Maschinenraum online',yes(v.maschinenraum_online)],['Aktive Station',v.active_station],['Servicegespräch',yes(v.service_active)],['Duplex',v.duplex],['RTP-Pufferlücken / spät',`${v.rtp_lost} / ${v.rtp_late}`],['Wiedergabereserve',`≥ ${v.rtp_prefill_ms??40} ms`],['WLAN-Sprachvorrang',v.ready?(v.rtp_priority===192?'aktiv':'nicht bestätigt'):'Sprachweg nicht bereit'],['Max. Medienabstand',`${v.media_max_gap_ms} ms`]]],
    ['Speicher & Laufzeit',[['Interner RAM frei',bytes(m.internal_free)],['Minimum',bytes(m.internal_min)],['Größter Block',bytes(m.internal_largest)],['PSRAM frei',bytes(m.psram_free)],['Laufzeit',`${Math.floor(s.uptime_ms/1000)} s`],['Simulationsüberläufe',s.lift_simulator.overruns],['Max. Web-Befehlszeit',`${s.web.max_command_us} µs`]]],
    ['Hardware & Telemetrie',[['RTC / SD / I/O',`${yes(h.rtc)} / ${yes(h.sd)} / ${yes(h.io)}`],['Gerätezeit',s.utc?new Date(s.utc*1000).toLocaleString('de-DE'):'Unbekannt'],['Eingänge / Ausgänge',`${h.inputs} / ${h.outputs}`],['ELENA',e.phase],['HTTP-Status',e.http_status],['Bestätigt / Fehler',`${e.accepted} / ${e.errors}`],['Verworfen',e.dropped]]]];
  $('diagnostic-cards').replaceChildren();
  for(const [title,rows] of cards){const card=document.createElement('article');card.className='diagnostic-card';const heading=document.createElement('h3');heading.textContent=title;card.append(heading);const list=document.createElement('dl');for(const [key,value]of rows){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=key;dd.textContent=String(value??'—');list.append(dt,dd);}card.append(list);$('diagnostic-cards').append(card);}
  text('sample-age',`Gerätestand ${s.snapshot_age_ms} ms alt · im Sprachbetrieb einmal pro Sekunde aktualisiert.`);
  if(n.diagnostic) {const result=document.createElement('p');result.textContent=`WLAN-Diagnose: ${n.diagnostic.phase} · ${n.diagnostic.result} ${n.diagnostic.hint}`;$('diagnostic-cards').append(result);}
  text('diagnostic-json',JSON.stringify(s,null,2));
}
$('download-diagnostics').addEventListener('click',()=>{if(!state)return;const {received,...data}=state,blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download='elena-zentrale-diagnose.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
function render(s) {
  const l=s.lift_simulator;
  $('priority').hidden=!s.busy;text('lift-state',l.state);text('position',`${(l.position_mm/1000).toFixed(2)} m`);text('target',`Ziel ${l.target===0?'EG':l.target}`);text('trips',l.trips);
  text('telemetry',s.elena.phase);text('buffer',s.elena.queued===4294967295?'Puffer wird vorbereitet':`${s.elena.queued} gepuffert · ${s.elena.accepted} bestätigt`);
  text('speed',`${(l.speed_mm_s/1000).toFixed(2)} m/s`);text('door',`${l.door_pct} %`);text('load',`${l.load_pct} %`);
  text('sim-hint',!l.enabled?'Simulator in der Konfiguration aktivieren und neu starten.':!l.time_ready?'Uhrzeit fehlt. Unter Diagnose die Geräteuhr setzen oder NTP abwarten.':l.notruf_hold?'Notruf-Halt: Nach Gesprächsende fortsetzen oder stoppen.':'Der Simulator läuft unabhängig vom geöffneten Browser.');
  $('car').style.transform=`translateY(${-Math.max(0,Math.min(12000,l.position_mm))/12000*326}px)`;
  $('door-left').style.width=$('door-right').style.width=`${(100-Math.max(0,Math.min(100,l.door_pct)))/2}%`;
  $('load-bar').style.width=`${Math.max(0,Math.min(100,l.load_pct))}%`;
  for(let f=0;f<5;f++){$(`floor-${f}`).classList.toggle('current',l.floor===f);$(`call-${f}`).classList.toggle('requested',!!(l.calls&(1<<f)));}
  text('ap-status',`${s.service_ap.active?'Aktiv':'Nicht verfügbar'} · ${s.service_ap.ssid} · ${s.service_ap.url} · ${s.service_ap.clients} verbunden`);
  if(!$('ap-ssid').value)$('ap-ssid').value=s.service_ap.ssid;
  text('device-version',`ESP32-S3 · Firmware ${s.version}`);rebootPending ||= s.service_ap.requires_reboot;$('restart-panel').hidden=!rebootPending;
  renderDiagnostics(s);locks();
}
async function refresh() {
  if(requestActive)return;requestActive=true;
  try {
    const next=await api('/api/status');next.received=Date.now();
    if(state&&next.uptime_ms<state.uptime_ms){rebootPending=false;awaitingReboot=false;configLoaded=false;}
    state=next;$('connection').classList.remove('offline');text('connection',next.busy?'Sprache hat Vorrang':'● Live verbunden');$('visual').classList.remove('stale');render(next);
    if(page==='configuration'&&!configLoaded&&!next.busy&&!pending)perform(loadConfig);
  }catch(error){
    if(error.status===429){text('connection','Sprache hat Vorrang');}
    else{$('connection').classList.add('offline');text('connection',awaitingReboot?'Neustart …':'Verbindung unterbrochen');$('visual').classList.add('stale');}
    locks();
  }
  finally{requestActive=false;setTimeout(refresh,document.hidden?3000:state?.busy||page!=='simulator'?1000:250);}
}
setInterval(locks,1000);locks();refresh();
