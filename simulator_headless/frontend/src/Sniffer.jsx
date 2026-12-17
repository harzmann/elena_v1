// Copyright (c) 2026 Jörg Harzmann. ELENA dual-port serial monitor.
import React, {useEffect, useRef, useState} from 'react';

const baudrates = [300,600,1200,2400,4800,9600,14400,19200,38400,57600,115200,230400,460800,921600];
const channel = alias => ({device:'',alias,baud:9600,bits:8,parity:'N',stop:1});
const defaults = {channels:[channel('Richtung A'),channel('Richtung B')],gap_ms:20,reconnect:false,retries:5,retry_seconds:3,record:true};
const ascii = hex => hex.split(' ').filter(Boolean).map(h=>{const n=parseInt(h,16);return n>=32&&n<127?String.fromCharCode(n):'·';}).join('');

export function Sniffer({request}) {
  const [settings,setSettings] = useState(defaults), [ports,setPorts] = useState([]), [status,setStatus] = useState(null);
  const [rows,setRows] = useState([]), [error,setError] = useState(''), [busy,setBusy] = useState(false);
  const [filter,setFilter] = useState(''), [direction,setDirection] = useState('all'), [format,setFormat] = useState('both');
  const [paused,setPaused] = useState(false), [follow,setFollow] = useState(true), [recordings,setRecordings] = useState([]);
  const [recording,setRecording] = useState(''), [archive,setArchive] = useState([]), [displayLost,setDisplayLost] = useState(0);
  const cursor = useRef(0), polling = useRef(false), initialized = useRef(false), end = useRef(null), archiveCursor = useRef(0);
  async function refresh() {
    if (polling.current) return;
    polling.current = true;
    try {
      const s = await request(`/api/sniffer/status?after=${cursor.current}`);
      setStatus(s);
      if (!initialized.current) {if(s.config)setSettings(s.config);initialized.current=true;}
      if (s.sequence < cursor.current) {cursor.current=0;setRows([]);}
      else if(s.frames.length) {cursor.current=s.frames.at(-1).seq;setRows(old=>[...old,...s.frames].slice(-1500));}
      if(s.display_gap)setDisplayLost(n=>n+s.display_gap);
    } catch(e) {setError(e.message);} finally {polling.current=false;}
  }
  const listPorts = async()=>{try{setPorts((await request('/api/sniffer/ports')).ports);}catch(e){setError(e.message);}};
  const listRecordings = async()=>{try{setRecordings((await request('/api/sniffer/recordings')).recordings);}catch(e){setError(e.message);}};
  useEffect(()=>{refresh();listPorts();listRecordings();const id=setInterval(refresh,500);return()=>clearInterval(id);},[]);
  const frozen = useRef([]);
  if(!paused)frozen.current=rows;
  const source = [...(recording ? archive : paused ? frozen.current : rows)].sort((a,b)=>a.mono_ns-b.mono_ns||a.seq-b.seq);
  const visible = source.filter(r=>(direction==='all'||r.channel===direction) && (!filter || `${r.hex} ${ascii(r.hex)} ${r.note}`.toLowerCase().includes(filter.toLowerCase())));
  useEffect(()=>{if(follow&&!paused&&!recording&&end.current){const panel=end.current.parentElement;panel.scrollTop=panel.scrollHeight;}},[rows,follow,paused,recording]);
  async function perform(task) {setBusy(true);setError('');try{await task();await refresh();await listRecordings();}catch(e){setError(e.message);}finally{setBusy(false);}}
  function change(index,key,value) {setSettings(s=>({...s,channels:s.channels.map((c,i)=>i===index?{...c,[key]:value}:c)}));}
  async function loadArchive(id,more=false) {
    try {const data=await request(`/api/sniffer/frames?session=${encodeURIComponent(id)}&after=${more?archiveCursor.current:0}`);
      if(!more)setRecording(id);setArchive(old=>more?[...old,...data.frames].slice(-1500):data.frames);
      archiveCursor.current=data.frames.at(-1)?.id || (more?archiveCursor.current:0);
    }catch(e){setError(e.message);}
  }
  return <section className="sniffer-page" aria-label="Serieller Sniffer">
    <div className="configuration-status"><div><strong>Zwei Richtungen. Eine Zeitleiste.</strong><p>Empfangsmonitor für die diDatatracker-Teststellung und andere geeignete Zweiport-TAPs. Keine Sendeoperationen.</p></div><b>{status?.running?'Erfassung läuft':'Erfassung gestoppt'}</b></div>
    {error&&<div className="notice" role="alert">{error}<button onClick={()=>setError('')}>Schließen</button></div>}
    <form className="panel settings-section lift-settings-form" onSubmit={e=>{e.preventDefault();perform(()=>request('/api/sniffer/start',settings));}}>
      <div className="section-heading"><h2>Empfangskanäle</h2><button type="button" onClick={listPorts}>USB-Ports aktualisieren</button></div>
      <fieldset disabled={busy||status?.running}><div className="sniffer-channels">{settings.channels.map((c,i)=><div className="sniffer-channel" key={i}>
        <h3>Kanal {'AB'[i]} · {status?.channels[i]?.state || 'nicht verbunden'}</h3>
        <label>USB-Port<select required value={c.device} onChange={e=>change(i,'device',e.target.value)}><option value="">Port auswählen …</option>{c.device&&!ports.some(p=>p.device===c.device)&&<option value={c.device}>{c.device} · nicht vorhanden</option>}{ports.map(p=><option key={p.device} value={p.device}>{p.device} · {p.description}{p.serial_number?` · ${p.serial_number}`:''}</option>)}</select></label>
        <label>Bezeichnung<input maxLength="40" value={c.alias} onChange={e=>change(i,'alias',e.target.value)}/></label>
        <div className="settings-grid"><label>Baudrate<select value={c.baud} onChange={e=>change(i,'baud',Number(e.target.value))}>{baudrates.map(b=><option key={b}>{b}</option>)}</select></label><label>Datenbits<select value={c.bits} onChange={e=>change(i,'bits',Number(e.target.value))}>{[5,6,7,8].map(b=><option key={b}>{b}</option>)}</select></label>
        <label>Parität<select value={c.parity} onChange={e=>change(i,'parity',e.target.value)}>{['N','E','O','M','S'].map(p=><option key={p}>{p}</option>)}</select></label><label>Stopbits<select value={c.stop} onChange={e=>change(i,'stop',Number(e.target.value))}>{[1,1.5,2].map(b=><option key={b}>{b}</option>)}</select></label></div>
        <p className="hint">{status?.channels[i]?.bytes||0} Byte empfangen · {status?.channels[i]?.retries||0} Wiederverbindungsversuche</p>{status?.channels[i]?.error&&<p role="alert">{status.channels[i].error}</p>}
      </div>)}</div>
      <div className="settings-grid"><label>Telegrammpause (ms)<input type="number" min="2" max="1000" value={settings.gap_ms} onChange={e=>setSettings(s=>({...s,gap_ms:Number(e.target.value)}))}/><span className="field-help">Gruppierung nach Host-Empfangspause, spätestens bei 4096 Byte. USB-Pufferung beeinflusst die Grenzen.</span></label>
      <label className="checkbox"><input type="checkbox" checked={settings.record} onChange={e=>setSettings(s=>({...s,record:e.target.checked}))}/>Lokal aufzeichnen (64 MiB Gesamtlimit)</label>
      <label className="checkbox"><input type="checkbox" checked={settings.reconnect} onChange={e=>setSettings(s=>({...s,reconnect:e.target.checked}))}/>Bei USB-Unterbrechung denselben Port erneut öffnen</label>
      {settings.reconnect&&<><label>Maximale Versuche je Kanal<input type="number" min="1" max="100" value={settings.retries} onChange={e=>setSettings(s=>({...s,retries:Number(e.target.value)}))}/></label><label>Abstand der Versuche (s)<input type="number" min="1" max="60" value={settings.retry_seconds} onChange={e=>setSettings(s=>({...s,retry_seconds:Number(e.target.value)}))}/></label></>}</div>
      <button className="primary" type="submit">Empfang starten</button></fieldset>
      <div className="buttons"><button type="button" disabled={busy||!status?.running} onClick={()=>perform(()=>request('/api/sniffer/stop',{}))}>Empfang und Aufnahme beenden</button><span>{status?.session?'Aufzeichnung aktiv':'Keine laufende Aufzeichnung'} · Warteschlange {status?.queue||0} · Aufnahmeverluste {status?.dropped||0}</span></div>
      {status?.recording_error&&<div className="notice" role="alert">Aufzeichnung gestört: {status.recording_error}. Liveempfang und gespeicherte Daten getrennt prüfen.</div>}
      <p className="hint">DTR/RTS und Flusssteuerung bleiben aus. Öffnen eines gewöhnlichen USB-Adapters kann dennoch Pegelimpulse erzeugen: nur den geeigneten Empfangs-TAP anschließen. Einstellungen werden gespeichert, Erfassung startet nach Neustart nicht automatisch.</p>
    </form>
    <section className="panel settings-section"><div className="section-heading"><h2>{recording?'Gespeicherte Aufnahme':'Live-Monitor'}</h2><div className="buttons"><button onClick={()=>{setRecording('');setArchive([]);}}>Liveansicht</button><button disabled={!!recording} onClick={()=>setPaused(v=>!v)}>{paused?'Anzeige fortsetzen':'Anzeige einfrieren'}</button><button onClick={()=>{setRows([]);setDisplayLost(0);}}>Liveanzeige leeren</button></div></div>
      <div className="sniffer-filters"><label>Richtung<select value={direction} onChange={e=>setDirection(e.target.value)}><option value="all">Alle / Ereignisse</option><option>A</option><option>B</option></select></label><label>Darstellung<select value={format} onChange={e=>setFormat(e.target.value)}><option value="both">HEX + ASCII</option><option value="hex">HEX</option><option value="ascii">ASCII</option></select></label><label>Inhalt suchen<input value={filter} onChange={e=>setFilter(e.target.value)} placeholder="HEX, ASCII oder Ereignis"/></label><label className="checkbox"><input type="checkbox" checked={follow} onChange={e=>setFollow(e.target.checked)}/>Automatisch folgen</label></div>
      <p className="hint">USB-Hostzeit, keine Hardware-Zeitstempel pro Byte. Sortierung nach erster Host-Empfangszeit je Rahmen. Livehistorie maximal 1500 Einträge; Filter und Anzeigepause beeinflussen die Aufnahme nicht. Verpasste Liveeinträge: {displayLost}.</p>
      <div className="sniffer-timeline" tabIndex="0"><table><thead><tr><th>Nr.</th><th>Hostzeit / Abstand</th><th>Kanal</th><th>Typ / Byte</th><th>Daten</th></tr></thead><tbody>{visible.map((r,i)=><tr className={`sniffer-row-${r.channel}`} key={r.seq}><td>{r.seq}</td><td>{new Date(r.utc*1000).toLocaleTimeString('de-DE',{hour12:false})}<small>{i?`${((r.mono_ns-visible[i-1].mono_ns)/1e6).toFixed(2)} ms`:'—'}</small></td><td>{r.channel}<small>{settings.channels['AB'.indexOf(r.channel)]?.alias}</small></td><td>{r.kind} / {r.size}</td><td><code>{format!=='ascii'&&r.hex}</code>{format!=='hex'&&<pre>{ascii(r.hex)}</pre>}{r.note&&<span>{r.note}</span>}</td></tr>)}</tbody></table><div ref={end}/>{!visible.length&&<p>Noch keine passenden Daten. Eine ruhende Verbindung erzeugt keine Testdaten.</p>}</div>
      {recording&&<button onClick={()=>loadArchive(recording,true)}>Nächste 200 Einträge laden</button>}
    </section>
    <section className="panel settings-section"><div className="section-heading"><h2>Lokale Aufnahmen</h2><button onClick={listRecordings}>Aktualisieren</button></div><p>{((status?.storage_bytes||0)/1048576).toFixed(1)} / 64 MiB · getrennt vom ELENA-Ausfallpuffer. Nach Erreichen des Limits stoppt die Aufzeichnung mit Fehlermeldung.</p>
      {recordings.map(r=><div className="sniffer-recording" key={r.id}><div><strong>{new Date(r.created*1000).toLocaleString('de-DE')}</strong><small>{r.ended?'Beendet':'Laufend'} · {r.config.channels.map(c=>c.alias||c.device).join(' ↔ ')} · {r.dropped} Aufnahmeverluste</small></div><div className="buttons"><button onClick={()=>loadArchive(r.id)}>Öffnen</button>{['csv','tsv'].map(f=><a key={f} href={`/api/sniffer/export?session=${r.id}&format=${f}`}>{f.toUpperCase()}</a>)}<button className="danger" disabled={status?.running} onClick={()=>{if(confirm('Diese lokale Aufnahme endgültig löschen?'))perform(async()=>{await request('/api/sniffer/delete',{session:r.id});if(recording===r.id){setRecording('');setArchive([]);}});}}>Löschen</button></div></div>)}
      {!recordings.length&&<p>Noch keine Aufnahmen vorhanden.</p>}
    </section>
  </section>;
}

export function ServiceAP({request}) {
  const [status,setStatus]=useState(null), [error,setError]=useState(''), [busy,setBusy]=useState(false);
  const [form,setForm]=useState(null), [notice,setNotice]=useState('');
  useEffect(()=>{let mounted=true;const refresh=()=>request('/api/service-ap/status').then(s=>{if(!mounted)return;setStatus(s);setForm(old=>old||{interface:s.devices.find(d=>d.ap_supported)?.interface||s.devices[0]?.interface||'',ssid:s.ssid||'ELENA-Service',password:'',address:s.address||'192.168.77.1/24',channel:s.channel||6,enabled:true});}).catch(e=>{if(mounted)setError(e.message);});refresh();const id=setInterval(refresh,3000);return()=>{mounted=false;clearInterval(id);};},[]);
  const change=(key,value)=>setForm({...form,[key]:value});
  async function save(e){e.preventDefault();setBusy(true);setError('');try{await request('/api/service-ap/config',form);setNotice('Auftrag angenommen. Bei WLAN-Änderungen anschließend neu mit dem Service-WLAN verbinden.');setForm(old=>({...old,password:''}));}catch(e){setError(e.message);}finally{setBusy(false);}}
  return <section className="panel settings-section service-ap"><h2>WLAN-AP konfigurieren</h2><p>Service-WLAN für Android und Notebook. Unterstützte USB-Sticks: LM816 und RT3070 mit installiertem AP-Treiber.</p>
    <div className="configuration-status"><strong>{status?.active?'Service-AP aktiv':'Service-AP nicht aktiv'}</strong><p>{status?.ssid} · {status?.address}</p>{status?.active&&<a href={`http://${status.address.split('/')[0]}:8080`}>Weboberfläche über WLAN öffnen</a>}</div>
    {error&&<p role="alert">{error}</p>}{notice&&<p role="status">{notice}</p>}{status?.operation?.message&&<p role="status">{status.operation.message}</p>}
    {status?.devices.map(d=><p key={d.interface}><b>{d.interface}</b> · {d.driver} · AP: {d.ap_supported===true?'bestätigt':d.ap_supported===false?'nicht unterstützt':'noch nicht prüfbar'}</p>)}
    {!status?.helper_available&&<p>WLAN-Konfigurationsdienst noch nicht installiert. Installationspaket aktualisieren.</p>}
    {form&&<form onSubmit={save}><div className="sniffer-filters">
      <label>Schnittstelle<select required value={form.interface} onChange={e=>change('interface',e.target.value)}><option value="">Bitte wählen</option>{status?.devices.map(d=><option key={d.interface} value={d.interface} disabled={d.ap_supported!==true}>{d.interface} · {d.driver}</option>)}</select></label>
      <label>WLAN-Name (SSID)<input required maxLength={32} pattern="[A-Za-z0-9 _.-]+" value={form.ssid} onChange={e=>change('ssid',e.target.value)}/></label>
      <label>Neues WLAN-Passwort<input type="password" autoComplete="new-password" minLength={8} maxLength={63} value={form.password} placeholder="Leer = beibehalten" onChange={e=>change('password',e.target.value)}/></label>
      <label>Funkkanal<select value={form.channel} onChange={e=>change('channel',Number(e.target.value))}>{[1,6,11].map(c=><option key={c} value={c}>Kanal {c} · 2,4 GHz</option>)}</select></label>
      <label>AP-Adresse / Netzmaske<input required value={form.address} onChange={e=>change('address',e.target.value)}/></label>
      <label className="checkbox"><input type="checkbox" checked={form.enabled} onChange={e=>change('enabled',e.target.checked)}/>AP aktivieren und automatisch starten</label>
    </div><p>Standardpasswort: <code>elena123</code>. Bei vorhandenem Profil bleibt ein leeres Passwortfeld unverändert. WPA2 benötigt 8–63 Zeichen; erlaubt sind Buchstaben, Ziffern und !@#$%&amp;*+_.=-.</p><p>Standardadresse: 192.168.77.1/24. DHCP vergibt die Client-Adressen. WLAN-Zugang und Webkonto haben getrennte Passwörter. Änderungen können die aktuelle WLAN-Verbindung unterbrechen.</p><button disabled={busy||status?.pending||!status?.helper_available}>{busy||status?.pending?'Wird angewendet …':'WLAN-Konfiguration anwenden'}</button></form>}
  </section>;
}
