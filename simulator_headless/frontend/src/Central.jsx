// Copyright (c) 2026 Joerg Harzmann. ELENA headless central configuration and voice diagnostics.
import React, {useEffect,useState} from 'react';
import logo from './assets/elena-logo.png?inline';

async function api(path,value){
  const response=await fetch('/api/central/'+path,value===undefined?{cache:'no-store',signal:AbortSignal.timeout(4000)}:{method:'POST',headers:{'Content-Type':'application/json','X-ELENA-UI':'1'},body:JSON.stringify(value),signal:AbortSignal.timeout(4000)});
  const result=await response.json();if(!response.ok)throw new Error(result.error||'Verbindung fehlgeschlagen');return result;
}
const pages={overview:'Zentrale',config:'Fahrkorb und Sprache',network:'WLAN und Service-AP',diagnostics:'Diagnose'};

function Network({busy,notify,direct}){
  const [status,setStatus]=useState(null),[mode,setMode]=useState('client'),[form,setForm]=useState(null),[saving,setSaving]=useState(false);
  async function load(){try{const next=await api('network');setStatus(next);}catch(e){notify(e.message);}}
  useEffect(()=>{load();},[]);
  useEffect(()=>{if(status)setForm({...status.configured[mode],password:''});},[status,mode]);
  if(!form)return <section className="panel">Netzwerkstatus wird geladen …</section>;
  if(direct)return <section className="panel settings-section"><h2>Service-WLAN und LAN-Router</h2><p>Das integrierte WLAN stellt den Zugang für die Fahrkorbsprechstelle bereit. Die Internetverbindung läuft über LAN.</p><p>Service-WLAN: <strong>{status.configured.ap.ssid}</strong> · Management: <strong>http://192.168.77.1:8080</strong></p><p>Der Pi leitet die verschlüsselte Verbindung weiter. Er verarbeitet keine Sprachframes. Die WLAN-Zugangsdaten dieses Versuchsaufbaus bleiben während der Sprachtests fest eingestellt.</p><pre className="protocol-observation">{status.interfaces.map(v=>`${v.name}: ${v.state} ${v.addresses.join(', ')}`).join('\n')}</pre><button onClick={load}>Status aktualisieren</button></section>;
  const change=(key,value)=>setForm(old=>({...old,[key]:value}));
  return <section className="panel settings-section lift-settings-form"><h2>WLAN-Verbindungen</h2><p>Das eingebaute WLAN verbindet die Zentrale mit dem Büro-AP. Der RT3070 stellt das separate Service-WLAN bereit.</p>
    <div className="configuration-navigation"><button onClick={()=>setMode('client')}>Büro-WLAN</button><button onClick={()=>setMode('ap')}>Service-AP</button><button onClick={load}>Status aktualisieren</button></div>
    <form onSubmit={async e=>{e.preventDefault();setSaving(true);try{await api('network',{...form,mode});notify('Änderung beauftragt. Die Verbindung kann kurz unterbrochen werden.');}catch(error){notify(error.message);}finally{setSaving(false);}}}><fieldset disabled={busy||saving}>
      <div className="settings-grid"><label>WLAN-Name<input value={form.ssid} onChange={e=>change('ssid',e.target.value)} maxLength={32} required/></label><label>Neues WLAN-Kennwort<input type="password" autoComplete="new-password" value={form.password} onChange={e=>change('password',e.target.value)} placeholder="Leer lassen: bisheriges Kennwort behalten" minLength={8} maxLength={63}/></label>
      {mode==='ap'&&<label>Funkkanal<select value={form.channel} onChange={e=>change('channel',Number(e.target.value))}>{[1,6,11].map(n=><option key={n}>{n}</option>)}</select></label>}</div>
      <label className="checkbox"><input type="checkbox" checked={form.enabled} onChange={e=>change('enabled',e.target.checked)}/>Verbindung aktiviert</label><button className="primary">Einstellungen speichern</button>
    </fieldset></form>{busy&&<p role="status">Notruf oder Sprache aktiv. Netzwerkeinstellungen sind gesperrt.</p>}
    <p>Service-Zugang: <strong>http://192.168.77.1:8080</strong></p><pre className="protocol-observation">{status.interfaces.map(v=>`${v.name}: ${v.state} ${v.addresses.join(', ')}`).join('\n')}</pre>{status.operation&&<p role="status">{status.operation.message}</p>}
  </section>;
}

function Settings({status,notify}){
  const [form,setForm]=useState(status.configuration),[saving,setSaving]=useState(false);
  return <section className="panel settings-section lift-settings-form"><h2>Fahrkorb und Sprachbetrieb</h2><p>Die vorhandene Fahrkorbsprechstelle bleibt für Mikrofon, Lautsprecher und Echounterdrückung zuständig.</p>
    <form onSubmit={async e=>{e.preventDefault();setSaving(true);try{await api('config',{cabin_ip:form.cabin_ip,duplex_mode:form.duplex_mode,max_call_s:Number(form.max_call_s)});notify(status.architecture==='direct_cabin'?'Im Fahrkorb gespeichert. Im Leerlauf neu starten, um die Änderungen zu aktivieren.':'Einstellungen übernommen; Speicherstatus unter Diagnose prüfen.');}catch(error){notify(error.message);}finally{setSaving(false);}}}><fieldset disabled={status.busy||saving}><div className="settings-grid">
      <label>Fahrkorb-IP<input readOnly={status.architecture==='direct_cabin'} value={form.cabin_ip} onChange={e=>setForm({...form,cabin_ip:e.target.value})} required/></label>
      <label>Sprachmodus<select value={form.duplex_mode} onChange={e=>setForm({...form,duplex_mode:e.target.value})}><option value="full">Vollduplex mit AEC</option><option value="half">Halbduplex</option></select></label>
      <label>Maximale Gesprächsdauer in Sekunden<input type="number" min="30" max={status.architecture==='direct_cabin'?600:3600} value={form.max_call_s} onChange={e=>setForm({...form,max_call_s:e.target.value})}/></label></div><button className="primary">Einstellungen speichern</button></fieldset></form>
    <p>Pilot-Gerät: {status.configuration.device_id}{status.architecture==='direct_cabin'?' · Direkte Pilotverbindung':` · Lokaler Sprachport: ${status.configuration.station_port}`}</p><p>Pilot-Zugang und Verbindungsschlüssel sind eingerichtet und werden hier nicht angezeigt.</p>
    {status.architecture==='direct_cabin'&&<DirectSettings status={status} notify={notify}/>}
  </section>;
}
function DirectSettings({status,notify}){
  const c=status.device_configuration||{};
  const [form,setForm]=useState({elena_host:c.elena_host||'',elena_device_id:c.elena_device_id||'',elena_token:'',p100_id:c.p100_id||'',mic_gain:c.mic_gain||2,speaker_gain:c.speaker_gain??.15}),[saving,setSaving]=useState(false);
  return <><h3>Direkte Verbindung zur Pilotzentrale</h3><form onSubmit={async e=>{e.preventDefault();setSaving(true);try{const next={...form,mic_gain:Number(form.mic_gain),speaker_gain:Number(form.speaker_gain)};if(!next.elena_token)delete next.elena_token;await api('device/config',next);notify('Im Fahrkorb gespeichert. Im Leerlauf neu starten, um die Änderungen zu aktivieren.');}catch(error){notify(error.message);}finally{setSaving(false);}}}><fieldset disabled={status.busy||saving}><div className="settings-grid">{[['elena_host','Pilot-Hostname'],['elena_device_id','Pilot-Gerätekennung'],['p100_id','P100-Kennung']].map(([key,title])=><label key={key}>{title}<input value={form[key]} onChange={e=>setForm({...form,[key]:e.target.value})} required/></label>)}<label>Neues Pilot-Token<input type="password" autoComplete="new-password" value={form.elena_token} onChange={e=>setForm({...form,elena_token:e.target.value})} placeholder="Leer lassen: bisheriges Token behalten"/></label><label>Mikrofonverstärkung<input type="number" min="0.1" max="16" step="0.1" value={form.mic_gain} onChange={e=>setForm({...form,mic_gain:e.target.value})}/></label><label>Lautsprecherpegel<input type="number" min="0" max="1" step="0.01" value={form.speaker_gain} onChange={e=>setForm({...form,speaker_gain:e.target.value})}/></label></div><button className="primary">Im Fahrkorb speichern</button></fieldset></form><button disabled={status.busy||saving} onClick={async()=>{try{await api('device/reboot',{});notify('Fahrkorb-Neustart beauftragt. Die Verbindung wird anschließend erneut geprüft.');}catch(e){notify(e.message);}}}>Fahrkorb im Leerlauf neu starten</button>{status.device_management?.requires_reboot&&<p role="status">Gespeicherte Einstellungen warten auf einen Neustart.</p>}</>;
}

export function CentralApp(){
  const [status,setStatus]=useState(null),[live,setLive]=useState(false),[page,setPage]=useState('overview'),[notice,setNotice]=useState('');
  useEffect(()=>{let active=true,timer;async function poll(){try{const next=await api('status');if(active){setStatus(next);setLive(true);}}catch{if(active)setLive(false);}if(active)timer=setTimeout(poll,document.hidden?5000:1000);}poll();return()=>{active=false;clearTimeout(timer);};},[]);
  const busy=!live||!status||status.busy;
  return <div className="app-shell"><aside className="sidebar"><div className="brand"><div className="sidebar-logo-panel"><img src={logo} alt="ELENA"/></div><div>ELENA<small>NOTRUFZENTRALE · LABOR</small></div></div><div className="sidebar-label">ARBEITSBEREICH</div><nav>{Object.entries(pages).map(([key,title])=><button className={page===key?'nav-active':''} key={key} onClick={()=>setPage(key)}>{title}</button>)}</nav><div className="sidebar-bottom"><span className={`status-dot ${live?'':'offline'}`}/><div>Raspberry Pi 3 B<small>{status?.version||'Verbindung wird aufgebaut'}</small></div></div></aside>
    <div className="main-shell"><header><div><div className="eyebrow">ZENTRALE / {pages[page].toUpperCase()}</div><h1>{pages[page]}</h1><p>Notruf und Sprache haben Vorrang.</p></div><span className={`live-badge ${live?'':'offline'}`}>{live?'Live verbunden':'Anzeige veraltet'}</span></header><div className="mobile-nav">{Object.entries(pages).map(([key,title])=><button key={key} onClick={()=>setPage(key)}>{title}</button>)}</div><main>
    {notice&&<div className="panel" role="status">{notice}<button onClick={()=>setNotice('')}>Schließen</button></div>}
    {!status?<section className="panel">Zentralendienst wird gestartet …</section>:<>
    {page==='overview'&&<><section className="panel settings-section"><h2>{live?(status.ready?'Verbindungen bereit':'Verbindungen prüfen'):'Status nicht aktuell'}</h2><p>Fahrkorb: <strong>{status.cabin.online?'Verbunden':'Nicht verbunden'}</strong> · Pilotzentrale: <strong>{status.cloud.connected?'Verbunden':'Nicht verbunden'}</strong></p><p>{status.pending||(!status.call.speaking&&[1,2,3].includes(status.call.sip_state))?'Ruf in Bearbeitung':status.call.speaking?'Sprachverbindung aktiv':'Kein Gespräch aktiv'}</p><p>Operator: {status.call.operator_connected?'Verbunden':'Nicht verbunden'} · Medien: {status.call.media_ready?'Bereit':'Inaktiv / Aushandlung'} · AEC Fahrkorb: {status.cabin.aec?'Bereit':'Nicht bereit'}</p>
      <button className="primary" disabled={busy||!status.cloud.connected} onClick={async()=>{try{await api('check-call',{});setNotice('Kontrollruf Typ 3 beauftragt.');}catch(e){setNotice(e.message);}}}>Kontrollruf Typ 3</button></section><section className="panel settings-section"><h2>Prüfstand</h2><p>{status.architecture==='direct_cabin'?'ESP32-Fahrkorb ⇄ Hetzner-Pilotzentrale; Pi als WLAN/LAN-Router':'ESP32-Fahrkorb ↔ Büro-WLAN ↔ Pi-Zentrale ↔ Hetzner-Pilotzentrale'}</p><p>Der Simulator ist auf dieser Zentrale nicht gestartet. Der Notruf wird an der Fahrkorbsprechstelle ausgelöst.</p><p>Dieser Versuchsaufbau wird digital geprüft. Die akustische Abnahme bleibt separat erforderlich.</p></section></>}
    {page==='config'&&<Settings status={{...status,busy}} notify={setNotice}/>}
    {page==='network'&&<Network busy={busy} notify={setNotice} direct={status.architecture==='direct_cabin'}/>}
    {page==='diagnostics'&&<section className="panel settings-section"><h2>Sprach- und Verbindungsdiagnose</h2><p>RTP-Verluste und lokale Mikrofon-/Wiedergabepuffer werden getrennt erfasst.</p><pre className="protocol-observation">{JSON.stringify({cabin:status.cabin,call:status.call,metrics:status.metrics,cloud:status.cloud,calls:status.calls,direct_voice:status.direct_diagnostics,cabin_playback:status.cabin_playback},null,2)}</pre><a href="/api/central/status" download="elena-central-status.json">Diagnose herunterladen</a></section>}
    </>}
    </main></div></div>;
}
