// Copyright (c) 2026 Jörg Harzmann. ELENA React control for sixteen independent lifts.
import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
import {Sniffer, ServiceAP} from './Sniffer';
import elenaLogo from './assets/elena-logo.png?inline';
import {CentralApp} from './Central';

const modes = ['Normal', 'Demo', 'Manuell', 'Personen'];
const profiles = ['Gemischt', 'Wohnhaus', 'Büro'];
const intensity = ['Ruhig', 'Normal', 'Stark'];
const bytes = n => `${(n / 1048576).toFixed(1)} MiB`;
const floorName = n => n == null ? 'Unbekannt' : n < 0 ? 'Zwischen Etagen' : n === 0 ? 'EG' : `Etage ${n}`;
const stateName = s => !s.running ? 'Gestoppt' : s.paused ? 'Pause' : s.clock_wait ? 'Warte auf Uhrzeit' : s.state;
const number = n => new Intl.NumberFormat('de-DE').format(n);
const protocols = {
  direct: {label: 'ELENA', icon: 'cloud', hint: 'HTTPS direkt an ELENA'},
  modbus_tcp: {label: 'Modbus/TCP', icon: 'network', hint: 'Modbus/TCP mit HTTPS-Weiterleitung an ELENA'},
  bacnet_ip: {label: 'BACnet/IP', icon: 'building', hint: 'BACnet/IP mit HTTPS-Weiterleitung an ELENA'},
  canopen_lift: {label: 'CANopen-Lift', icon: 'bus', hint: 'CANopen-Lift mit HTTPS-Weiterleitung an ELENA'},
};

function Icon({name, size = 20}) {
  const paths = {grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
    lift: 'M5 2h14v20H5z M9 17V9l3-3 3 3 M12 6v11',
    network: 'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4 M6 16v-4h12v4',
    building: 'M5 21V3h14v18 M3 21h18 M9 7h1 M14 7h1 M9 11h1 M14 11h1 M10 21v-6h4v6',
    bus: 'M3 8h18 M3 16h18 M6 8v8 M12 8v8 M18 8v8 M4 5v6 M20 13v6',
    cloud: 'M7 18H6a4 4 0 0 1-1-8 7 7 0 0 1 13-1 4.5 4.5 0 0 1 0 9h-1 M12 12v10 M9 19l3 3 3-3',
    clock: 'M12 8v5l3 2 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
    check: 'M5 12l4 4L19 6', play: 'M8 5l11 7-11 7z', pause: 'M8 5v14 M16 5v14',
    stop: 'M6 6h12v12H6z', settings: 'M4 6h16 M4 12h16 M4 18h16 M8 3v6 M16 9v6 M10 15v6',
    download: 'M12 3v12 M7 10l5 5 5-5 M4 17v4h16v-4', users: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M20 21v-2a4 4 0 0 0-3-4 M13 6a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M17 2a4 4 0 0 1 0 8'};
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] || paths.grid}/></svg>;
}

function ProtocolBadge({protocol}) {
  const info = protocols[protocol];
  return <span className={`protocol-badge protocol-${info ? protocol : 'unknown'}`} title={info?.hint || 'Protokoll nicht bekannt'} aria-label={`Protokoll: ${info?.label || 'Unbekannt'}`}><Icon name={info?.icon || 'settings'} size={14}/><span>{info?.label || 'Unbekannt'}</span></span>;
}

async function request(path, value) {
  const response = await fetch(path, value === undefined ? {cache: 'no-store'} : {
    method: 'POST', headers: {'Content-Type': 'application/json', 'X-ELENA-UI': '1'}, body: JSON.stringify(value),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
  return result;
}

function Metric({icon, title, value, note, warning}) {
  return <div className={`metric ${warning ? 'warning' : ''}`}><span className="metric-icon"><Icon name={icon}/></span><span className="metric-title">{title}</span><strong>{value}</strong><small>{note}</small></div>;
}

function Shaft({state: s}) {
  return <div className="lift-visual"><div className="floor-stack">{[4, 3, 2, 1, 0].map(f => <div key={f} className={s.floor === f ? 'current-floor' : ''}>{f === 0 ? 'EG' : `0${f}`}</div>)}</div>
    <div className="shaft"><div className="shaft-guide"/><div className="car" style={{transform: `translateY(${-Math.max(0, Math.min(12000, s.position_mm)) / 12000 * 326}px)`}}>
      <div className="car-people">{'●'.repeat(s.onboard)}</div><div className="door left" style={{width: `${(100 - s.door_pct) / 2}%`}}/><div className="door right" style={{width: `${(100 - s.door_pct) / 2}%`}}/><div className="load"><i style={{width: `${Math.min(100, s.load_pct)}%`}}/></div>
    </div></div><div className="call-stack">{[4, 3, 2, 1, 0].map(f => <div key={f}><span className={s.up & (1 << f) ? 'call-active' : ''}>▲</span><span className={s.down & (1 << f) ? 'call-active' : ''}>▼</span><span className={s.car & (1 << f) ? 'call-active' : ''}>●</span><small>{s.waiting[f]} warten</small></div>)}</div></div>;
}

function LiveShaft({lift, revision}) {
  const [frame, setFrame] = useState(null), [fresh, setFresh] = useState(false);
  useEffect(() => {
    let active = true, timer, watchdog;
    const controller = new AbortController();
    setFrame(null); setFresh(false);
    const poll = async () => {
      try {
        const response = await fetch(`/api/live?lift=${lift.id}`, {cache: 'no-store', signal: controller.signal});
        if (!response.ok) throw new Error('Liveansicht nicht verfügbar');
        const next = await response.json();
        if (active && next.state) {
          setFrame(next.state); setFresh(true);
          clearTimeout(watchdog); watchdog = setTimeout(() => setFresh(false), 1000);
        }
      } catch {if (active) setFresh(false);}
      // One outstanding request. Hidden tabs do not consume the Pi's CPU.
      if (active) timer = setTimeout(poll, document.hidden ? 1000 : 200);
    };
    poll();
    return () => {active = false; controller.abort(); clearTimeout(timer); clearTimeout(watchdog);};
  }, [lift.id, revision]);
  return <div className={`live-shaft ${fresh ? '' : 'stale'}`}><Shaft state={frame || lift.state}/><small className="hint" role="status">{fresh ? 'Liveanimation · unabhängig vom Sendeintervall' : 'Liveanimation wartet · letzter Stand'}</small></div>;
}

function LiftSettings({lift, perform, onSaved, disabled}) {
  const [form, setForm] = useState({...lift.config, token: ''});
  const signature = JSON.stringify(lift.config);
  useEffect(() => {setForm({...lift.config, token: ''});}, [signature]);
  const change = (key, value) => setForm(old => ({...old, [key]: value}));
  const submit = event => {
    event.preventDefault();
    let acquisition;
    try {acquisition={...form.acquisition,mapping:JSON.parse(form.mappingText ?? JSON.stringify(form.acquisition.mapping)),floors:JSON.parse(form.floorsText ?? JSON.stringify(form.acquisition.floors))};}
    catch {perform(() => Promise.reject(new Error('Zuordnung und Etagentabelle müssen gültiges JSON sein.')));return;}
    const settings = {name: form.name, mode: Number(form.mode), profile: Number(form.profile), clock: Number(form.clock), intensity: Number(form.intensity), seed: Number(form.seed), autostart: form.autostart, device_id: form.device_id.trim(),acquisition};
    if (form.token) settings.token = form.token.trim();
    if (!settings.device_id) settings.token = '';
    perform(async () => {await request('/api/config/lift', {lift: lift.id, settings}); onSaved();});
  };
  return <form className="lift-settings-form" onSubmit={submit}><fieldset disabled={lift.state.running || disabled}>
    <section className="panel settings-section"><div className="settings-section-heading"><Icon name="settings"/><div><h2>Quelle und Protokoll</h2><p>Emulator und reale Steuerung verwenden denselben Adapter. Reale Anlagen werden ausschließlich ausgelesen.</p></div></div><div className="settings-grid">
      <label>Quelle<select value={form.acquisition.kind} onChange={e=>change('acquisition',{...form.acquisition,kind:e.target.value,test_fault:'none'})}><option value="simulated">Simulation</option><option value="physical">Reale Steuerung</option></select></label>
      <label>Erfassungsweg<select value={form.acquisition.protocol} onChange={e=>{change('acquisition',{...form.acquisition,protocol:e.target.value,mapping:{},port:e.target.value==='modbus_tcp'?15020+lift.id:47820+lift.id});change('mappingText','{}');}}>{['direct','modbus_tcp','bacnet_ip','canopen_lift'].map(v=><option key={v}>{v}</option>)}</select></label>
      <label>IP / Host<input value={form.acquisition.host} onChange={e=>change('acquisition',{...form.acquisition,host:e.target.value})}/><span className="field-help">Emulatoren sind an die lokale Loopback-Adresse gebunden.</span></label>
      <label>Port<input type="number" min="1" max="65535" value={form.acquisition.port} onChange={e=>change('acquisition',{...form.acquisition,port:Number(e.target.value)})}/></label>
      <label>Modbus Unit-ID<input type="number" min="0" max="247" value={form.acquisition.unit} onChange={e=>change('acquisition',{...form.acquisition,unit:Number(e.target.value)})}/></label>
      <label>CAN-Schnittstelle<input value={form.acquisition.can_interface} onChange={e=>change('acquisition',{...form.acquisition,can_interface:e.target.value})}/></label>
      <label>CAN Node-ID<input type="number" min="1" max="127" value={form.acquisition.node} onChange={e=>change('acquisition',{...form.acquisition,node:Number(e.target.value)})}/></label>
      <label>CAN-Erfassung<select value={form.acquisition.can_mode} onChange={e=>change('acquisition',{...form.acquisition,can_mode:e.target.value})}><option value="sdo">SDO-Lesezugriffe</option><option value="passive">Passiver PDO-Empfang</option></select></label>
      <label>Abfrageintervall (ms)<input type="number" min="100" max="60000" value={form.acquisition.poll_ms} onChange={e=>change('acquisition',{...form.acquisition,poll_ms:Number(e.target.value)})}/></label>
      <label>Veraltet nach (ms)<input type="number" min="100" max="3600000" value={form.acquisition.stale_ms} onChange={e=>change('acquisition',{...form.acquisition,stale_ms:Number(e.target.value)})}/></label>
      <label>Profilkennung<input value={form.acquisition.profile} onChange={e=>change('acquisition',{...form.acquisition,profile:e.target.value})}/></label>
      <label>Profilrevision<input value={form.acquisition.revision} onChange={e=>change('acquisition',{...form.acquisition,revision:e.target.value})}/></label>
      <label>Protokolltest<select disabled={form.acquisition.kind==='physical'} value={form.acquisition.test_fault} onChange={e=>change('acquisition',{...form.acquisition,test_fault:e.target.value})}><option value="none">Normal</option><option value="offline">Verbindung unterbrechen</option><option value="frozen">Werte einfrieren</option><option value="invalid">Ungültiger Türwert</option></select></label>
      <label>Zählerauflösung<input type="number" min="1" max="1000000" value={form.acquisition.trips_resolution} onChange={e=>change('acquisition',{...form.acquisition,trips_resolution:Number(e.target.value)})}/></label>
      <label>Datenpunktzuordnung (JSON)<textarea rows="9" value={form.mappingText ?? JSON.stringify(form.acquisition.mapping,null,2)} onChange={e=>change('mappingText',e.target.value)}/><span className="field-help">Leeres Objekt verwendet das eigene Referenzprofil. Reale Steuerungen benötigen ihre geprüfte Zuordnung.</span></label>
      <label>Etagenzuordnung (JSON)<textarea rows="9" value={form.floorsText ?? JSON.stringify(form.acquisition.floors,null,2)} onChange={e=>change('floorsText',e.target.value)}/><span className="field-help">Quellwert → interner nichtnegativer Etagenindex.</span></label>
    </div></section>
    <section className="panel settings-section" aria-labelledby="simulation-settings-title"><div className="settings-section-heading"><Icon name="settings"/><div><h2 id="simulation-settings-title">Simulation und Personenbetrieb</h2><p>Betriebsart, Verkehrsprofil und Startbedingungen dieses Aufzugs.</p></div></div>
      <div className="settings-grid"><label>Name<input value={form.name} maxLength="64" onChange={e => change('name', e.target.value)} required/></label><label>Modus<select value={form.mode} onChange={e => change('mode', e.target.value)}>{modes.map((v, i) => <option key={v} value={i}>{v}</option>)}</select></label>
      <label>Verkehrsprofil<select value={form.profile} onChange={e => change('profile', e.target.value)}>{profiles.map((v, i) => <option key={v} value={i}>{v}</option>)}</select></label><label>Auslastung<select value={form.intensity} onChange={e => change('intensity', e.target.value)}>{intensity.map((v, i) => <option key={v} value={i}>{v} · {[30, 120, 360][i]} Pers./h</option>)}</select></label>
      <label>Zeitbasis<select value={form.clock} onChange={e => change('clock', e.target.value)}><option value="0">Tagesverlauf</option><option value="1">Dauerbetrieb</option></select><span className="field-help">{Number(form.clock) === 0 ? 'Europe/Berlin mit Sommerzeit. Benötigt eine gültige Systemzeit.' : 'Zeitunabhängig. Funktioniert auch ohne synchronisierte Uhrzeit.'}</span></label><label>Zufallsstartwert<input type="number" min="1" max="4294967295" value={form.seed} onChange={e => change('seed', e.target.value)} required/><span className="field-help">Eigener Startwert für einen reproduzierbaren Simulationslauf.</span></label></div>
      <label className="checkbox"><input type="checkbox" checked={form.autostart} onChange={e => change('autostart', e.target.checked)}/>Automatisch nach Dienststart starten</label>
    </section>
    <section className="panel settings-section" aria-labelledby="elena-settings-title"><div className="settings-section-heading"><Icon name="cloud"/><div><h2 id="elena-settings-title">ELENA-Gerätezugang</h2><p>Dieser Zugang gehört ausschließlich zu {lift.config.name}. Die Serveradresse gilt für die gesamte Flotte.</p></div></div>
      <div className="settings-grid"><label>Geräte-ID<input value={form.device_id} onChange={e => change('device_id', e.target.value)} autoComplete="off" placeholder="UUID aus der Webzentrale"/></label><label>Gerätetoken<input type="password" value={form.token} onChange={e => change('token', e.target.value)} autoComplete="new-password" placeholder={lift.config.token_set ? 'Vorhandenes Token behalten' : 'Gerätetoken eintragen'}/></label></div>
      <p className="field-help">Ein leeres Tokenfeld behält ein vorhandenes Token bei. Gerätezugänge werden nicht im Klartext zurückgegeben.</p>
    </section>
    <div className="settings-actions"><p>Änderungen werden gespeichert und gelten beim nächsten Start dieses Aufzugs.</p><button className="primary" type="submit"><Icon name="check" size={18}/> Einstellungen speichern</button></div>
  </fieldset></form>;
}

function LiftConfiguration({lift, lifts, perform, onSaved, onBack, onSelect, onStop, disabled, revision}) {
  return <section className="lift-configuration" aria-label="Aufzugskonfiguration"><div className="configuration-navigation"><button onClick={onBack}>← Zur Flottenübersicht</button><label>Aufzug auswählen<select value={lift.id} onChange={e => onSelect(Number(e.target.value))}>{lifts.map(v => <option key={v.id} value={v.id}>{v.config.name}</option>)}</select></label></div>
    <div className={`configuration-status ${lift.state.running ? 'is-running' : ''}`} role="status"><div><strong>{stateName(lift.state)}</strong><p>{lift.state.running ? 'Beende diesen Aufzug, um seine Einstellungen zu ändern. Die übrigen Simulationen laufen weiter.' : 'Dieser Aufzug ist gestoppt. Alle Einstellungen können jetzt bearbeitet werden.'}</p></div>{lift.state.running && <button className="danger" disabled={disabled} onClick={onStop}><Icon name="stop" size={17}/>Simulation beenden</button>}</div>
    <LiftSettings key={revision} lift={lift} perform={perform} onSaved={onSaved} disabled={disabled}/>
  </section>;
}

function ServerSettings({fleet, perform}) {
  const [url, setUrl] = useState(fleet.elena_url);
  const [seconds, setSeconds] = useState(fleet.sample_seconds);
  return <section className="panel server-panel"><div className="panel-title"><Icon name="cloud"/><h2>Verbindung zur ELENA-Webzentrale</h2></div><p>Alle 16 Aufzüge übertragen über diesen Server. Jeder Aufzug verwendet seine eigene Geräte-ID und sein eigenes Token.</p>
    <form onSubmit={event => {event.preventDefault(); perform(() => request('/api/config/server', {elena_url: url.trim(), sample_seconds: Number(seconds)}));}}><label>HTTPS-Basisadresse<input type="url" value={url} onChange={e => setUrl(e.target.value)} placeholder="https://elena.example.de"/></label><label>Regelmäßiger Status alle … Sekunden<input type="number" min="1" max="60" value={seconds} onChange={e => setSeconds(e.target.value)}/></label><p className="hint">Zustandswechsel werden zusätzlich erfasst. Eine andere Serveradresse kann erst bei leerem Übertragungspuffer gespeichert werden.</p><button className="primary">Verbindungseinstellungen speichern</button></form></section>;
}

function LoginSettings() {
  const [current,setCurrent]=useState(''), [password,setPassword]=useState(''), [repeat,setRepeat]=useState('');
  const [busy,setBusy]=useState(false), [error,setError]=useState(''), [saved,setSaved]=useState(false);
  async function save(action){
    setError('');
    if(!current){setError('Bitte das aktuelle Login-Passwort eingeben.');return;}
    if(action==='set'&&password!==repeat){setError('Die neuen Passwörter stimmen nicht überein.');return;}
    setBusy(true);
    try{await request('/api/account/password',{action,current_password:current,password:action==='reset'?'':password});setCurrent('');setPassword('');setRepeat('');setSaved(true);}
    catch(e){setError(e.message);}finally{setBusy(false);}
  }
  return <section className="lift-configuration"><section className="panel settings-section lift-settings-form"><h2>Login-Passwort</h2><p>Benutzername: <strong>admin</strong> · Standardpasswort: <code>elena123</code>.</p><p>Hier legst du ein neues Passwort fest oder setzt das Login auf den Standard zurück. Das WLAN-Passwort wird unter WLAN-AP verwaltet.</p>
    {error&&<p role="alert">{error}</p>}
    {saved?<div role="status"><p>Login-Passwort gespeichert. Bisherige Zugangsdaten sind ab sofort ungültig. Bitte bei der nächsten Anmeldung das neue Passwort verwenden.</p><button className="primary" onClick={()=>window.location.reload()}>Neu anmelden</button></div>:<form onSubmit={e=>{e.preventDefault();save('set');}}>
      <label>Aktuelles Login-Passwort<input type="password" required autoComplete="current-password" maxLength={128} value={current} onChange={e=>setCurrent(e.target.value)}/></label>
      <div className="settings-grid"><label>Neues Login-Passwort<input type="password" required autoComplete="new-password" minLength={8} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)}/></label><label>Neues Passwort wiederholen<input type="password" required autoComplete="new-password" minLength={8} maxLength={128} value={repeat} onChange={e=>setRepeat(e.target.value)}/></label></div>
      <p>8–128 Zeichen. Das Passwort wird als gesalzener Hash gespeichert.</p><div className="buttons"><button className="primary" disabled={busy}>Passwort setzen / ändern</button><button type="button" disabled={busy} onClick={()=>save('reset')}>Auf elena123 zurücksetzen</button></div>
    </form>}
    <h3>Passwort vergessen?</h3><p>Für die Rücksetzung über dieses Menü wird das aktuelle Passwort benötigt. Alternativ per SSH am Pi:</p><pre>sudo -u elena-simulator python3 /opt/elena-simulator/app.py --reset-password{'\n'}sudo systemctl restart elena-simulator</pre><p>Der Neustart beginnt neue Simulationsläufe. Der Ausfallpuffer bleibt erhalten.</p>
  </section></section>;
}

function App() {
  const [fleet, setFleet] = useState(null), [selected, setSelected] = useState(0), [page, setPage] = useState('fleet');
  const [live, setLive] = useState(false), [notice, setNotice] = useState(''), [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0), [fault, setFault] = useState(1), [manualFloor, setManualFloor] = useState(0);
  const runningRequest = useRef(false);
  const refresh = async () => {
    if (runningRequest.current) return;
    runningRequest.current = true;
    try {setFleet(await request('/api/status')); setLive(true);} catch {setLive(false);} finally {runningRequest.current = false;}
  };
  useEffect(() => {refresh(); const timer = setInterval(refresh, 1000); return () => clearInterval(timer);}, []);
  const perform = async task => {setBusy(true); try {await task(); setRevision(n => n + 1); setNotice('Änderung übernommen.'); await refresh();} catch (error) {setNotice(error.message);} finally {setBusy(false);}};
  const command = (lift, action, argument = 0) => {
    if (action === 'stop' && !confirm('Ausgewählten Betrieb beenden? Simulierte Personen und Rufe werden geleert. Gepufferte Meldungen bleiben erhalten.')) return;
    perform(() => request('/api/command', {lift, action, argument}));
  };
  const choose = id => {setSelected(id);};
  const lifts = fleet?.lifts || [], lift = lifts[selected], state = lift?.state;
  const active = lifts.filter(l => l.state.running && !l.state.paused).length;
  const completed = lifts.reduce((sum, l) => sum + l.state.completed, 0);
  const dropped = (fleet?.buffer.dropped || 0) + lifts.reduce((sum, l) => sum + l.ram_dropped, 0);
  return <div className="app-shell"><aside className="sidebar"><div className="brand"><div className="sidebar-logo-panel"><img src={elenaLogo} alt="ELENA"/></div><div>ELENA<small>SIMULATION LAB</small></div></div><div className="sidebar-label">ARBEITSBEREICH</div><nav><button className={['fleet','lift-settings'].includes(page) ? 'nav-active' : ''} onClick={() => setPage('fleet')}><Icon name="grid"/> Aufzugsflotte <span>16</span></button><button className={page === 'server' ? 'nav-active' : ''} onClick={() => setPage('server')}><Icon name="cloud"/> ELENA-Verbindung</button><button className={page === 'sniffer' ? 'nav-active' : ''} onClick={() => setPage('sniffer')}><Icon name="network"/> Sniffer</button><button className={page === 'service-ap' ? 'nav-active' : ''} onClick={() => setPage('service-ap')}><Icon name="network"/> WLAN-AP</button><button className={page === 'login' ? 'nav-active' : ''} onClick={() => setPage('login')}><Icon name="settings"/> Login-Passwort</button></nav><div className="sidebar-bottom"><span className={`status-dot ${live ? '' : 'offline'}`}/><div>Raspberry Pi · Headless<small>{fleet?.version || 'Verbindung wird aufgebaut'}</small></div></div></aside>
    <div className="main-shell"><header><div><div className="eyebrow">SIMULATION / {page === 'fleet' ? 'ÜBERSICHT' : page === 'lift-settings' ? 'AUFZUG / EINSTELLUNGEN' : 'KONFIGURATION'}</div><h1>{page === 'lift-settings' ? `${lift?.config.name || 'Aufzug'} konfigurieren` : page === 'fleet' ? 'Deine virtuelle Aufzugsflotte' : page === 'sniffer' ? 'Serieller Sniffer' : page === 'service-ap' ? 'Service-WLAN' : page === 'login' ? 'Login verwalten' : 'ELENA-Verbindung'}</h1><p>16 unabhängige Aufzüge. Ein gemeinsames Labor.</p></div><span className={`live-badge ${live ? '' : 'offline'}`}><span className="status-dot"/>{live ? 'Live verbunden' : 'Offline · Anzeige veraltet'}</span></header>
    <div className="mobile-nav"><button onClick={() => setPage('fleet')}>Aufzugsflotte</button><button onClick={() => setPage('server')}>ELENA-Verbindung</button><button onClick={() => setPage('sniffer')}>Sniffer</button><button onClick={() => setPage('service-ap')}>WLAN-AP</button><button onClick={() => setPage('login')}>Login-Passwort</button></div>
    <main>{!fleet ? <div className="panel loading">Verbindung zum Simulator wird aufgebaut …</div> : <>
      {['fleet','server'].includes(page) && <div className="metrics"><Metric icon="lift" title="Simulationen aktiv" value={`${active} / 16`} note="Fünf Haltestellen pro Aufzug"/><Metric icon="users" title="Personen befördert" value={number(completed)} note="Summe der aktuellen Läufe"/><Metric icon="cloud" title="Ausfallpuffer" value={number(fleet.buffer.pending)} note={`${bytes(fleet.buffer.bytes)} / ${bytes(fleet.buffer.max_bytes)} · älteste ${Math.round(fleet.buffer.oldest_age_s)} s`} warning={dropped > 0}/><Metric icon="clock" title="Systemzeit" value={fleet.clock_valid ? 'Synchronisiert' : 'Uhrzeit fehlt'} note={fleet.clock_valid ? 'UTC · Tagesprofile Europe/Berlin' : 'Dauerbetrieb ist weiterhin möglich'} warning={!fleet.clock_valid}/></div>}
      {(notice || fleet.storage_error) && <div className="notice" role="status">{fleet.storage_error || notice}<button aria-label="Hinweis schließen" onClick={() => setNotice('')}>×</button></div>}
      {page === 'login' ? <LoginSettings/> : page === 'sniffer' ? <Sniffer request={request}/> : page === 'service-ap' ? <ServiceAP request={request}/> : page === 'server' ? <ServerSettings fleet={fleet} perform={perform}/> : page === 'lift-settings' ? <LiftConfiguration key={selected} lift={lift} lifts={lifts} perform={perform} onSaved={() => setRevision(n => n + 1)} revision={revision} onBack={() => setPage('fleet')} onSelect={setSelected} onStop={() => command(selected, 'stop')} disabled={busy || !live}/> : <><div className="section-heading"><div><h2>Aufzüge im Überblick</h2><p>Wähle einen Aufzug für Liveansicht und Einstellungen.</p></div><div className="toolbar"><button disabled={busy || !live} onClick={() => command('all', 'start')}><Icon name="play" size={16}/>Alle starten</button><button disabled={busy || !live} onClick={() => command('all', 'pause')}><Icon name="pause" size={16}/>Pause</button><button disabled={busy || !live} onClick={() => command('all', 'resume')}>Fortsetzen</button><button className="danger" disabled={busy || !live} onClick={() => command('all', 'stop')}><Icon name="stop" size={16}/>Beenden</button></div></div>
      <div className="workspace"><section className="fleet">{lifts.map(l => <button key={l.id} className={`tile ${selected === l.id ? 'selected' : ''}`} onClick={() => choose(l.id)}><div className="tile-top"><span className="tile-icon"><Icon name="lift"/></span><span className={`pill ${l.state.running && !l.state.paused ? 'active' : ''}`}>{l.state.paused ? 'Pause' : l.state.running ? 'Aktiv' : 'Gestoppt'}</span></div><strong>{l.config.name}</strong><ProtocolBadge protocol={l.config.acquisition.protocol}/><span className="tile-state">{stateName(l.state)}</span><div className="tile-position"><b>{floorName(l.state.floor)}</b><span>→ {floorName(l.state.target)}</span></div><div className="mini-track"><i style={{width: `${Math.min(100, l.state.load_pct)}%`}}/></div><div className="tile-meta"><span>{l.config.acquisition.kind==='physical'?'Personenzahl unbekannt':`${l.state.onboard} / 8 Personen`}</span><span>{l.state.trips ?? '—'} Fahrten</span></div><div className={`tile-network ${l.network.failures ? 'network-warning' : ''}`}><span className={`status-dot ${l.network.status === 'verbunden' ? '' : 'idle'}`}/>{l.network.status}<span>{l.pending > 0 ? `${l.pending} ${l.pending === 1 ? "Meldung" : "Meldungen"} offen` : ''}</span></div></button>)}</section>
      <aside className="panel detail"><div className="detail-title"><div><span className="eyebrow">AUFZUG {String(selected + 1).padStart(2, '0')}</span><h2>{lift.config.name}</h2><ProtocolBadge protocol={lift.config.acquisition.protocol}/></div><span className="pill active">{modes[state.mode]}</span></div><div className="detail-navigation"><span>Liveansicht</span><button onClick={() => setPage('lift-settings')}><Icon name="settings" size={15}/>Einstellungen öffnen</button></div>
      <><div className="detail-status"><span>{stateName(state)}</span><small>{lift.config.acquisition.kind==='physical'?'Reale Erfassung':`${profiles[lift.config.profile]} · ${intensity[lift.config.intensity]}`}</small></div>{lift.config.acquisition.kind==='simulated'&&<LiveShaft key={selected} lift={lift} revision={revision}/>}<div className="car-stats"><div><small>Last</small><strong>{lift.config.acquisition.kind==='physical' ? `${state.load_pct ?? '—'} %` : `${state.kg} / 630 kg`}</strong></div><div><small>Aktive Personen</small><strong>{lift.config.acquisition.kind==='physical' ? 'Unbekannt' : `${state.active} / 128`}</strong></div><div><small>Bedienrichtung</small><strong>{state.direction > 0 ? '↑ Aufwärts' : state.direction < 0 ? '↓ Abwärts' : '—'}</strong></div></div>
      {lift.observed&&<details open><summary>Erfasster Zustand · {lift.observed.connection}</summary><p className="hint">{lift.observed.error||'Protokollwerte empfangen'} · Alter {lift.observed.age_ms} ms</p><pre className="protocol-observation">{JSON.stringify(lift.observed.metrics,null,2)}</pre></details>}
      {lift.observed&&<details><summary>Empfangene Protokolldaten</summary><pre className="protocol-observation">{JSON.stringify({decoded:lift.observed.raw,frames:lift.observed.frames},null,2)}</pre></details>}
      {lift.rejected>0&&<div className="notice">{lift.rejected} Datensätze zur Prüfung zurückgestellt.<button onClick={()=>perform(()=>request('/api/retry-rejected',{lift:selected}))}>Erneut übertragen</button></div>}
      <div className="buttons"><button className="primary" disabled={busy || !live} onClick={() => command(selected, 'start')}><Icon name="play" size={15}/>Start</button><button disabled={busy || !live} onClick={() => command(selected, state.paused ? 'resume' : 'pause')}>{lift.config.acquisition.kind==='physical' ? 'Erfassung anhalten' : state.paused ? 'Fortsetzen' : 'Pause'}</button><button className="danger" disabled={busy || !live} onClick={() => command(selected, 'stop')}>Beenden</button></div>
      {lift.config.acquisition.kind==='simulated'&&<details><summary>Testfunktionen und Diagnose</summary><label>Fehlerfunktion<select value={fault} onChange={e => setFault(Number(e.target.value))}>{['Lichtschranke', 'Überlast', 'Not-Halt', 'Netzausfall', 'Brandfahrt', 'Inspektion', 'Wartung', 'Türfehler', 'Sicherheitskreis'].map((name, i) => <option key={name} value={i + 1}>{name}</option>)}</select></label><div className="buttons"><button onClick={() => command(selected, 'fault', fault)}>Auslösen</button><button onClick={() => command(selected, 'clear')}>Quittieren</button></div><label>Manuelles Kabinenziel<select value={manualFloor} onChange={e => setManualFloor(Number(e.target.value))}>{[0, 1, 2, 3, 4].map(f => <option key={f} value={f}>{floorName(f)}</option>)}</select></label><button disabled={state.mode !== 2} onClick={() => command(selected, 'call', manualFloor)}>Kabinentaste betätigen</button><p className="hint">Unterdrückte Ankünfte: {state.suppressed} · verlorene Personenereignisse: {state.event_lost} · verworfene Meldungen: {lift.buffer_dropped + lift.ram_dropped}</p></details>}
      <div className="downloads"><a href={`/api/export?lift=${selected}&kind=person`}><Icon name="download" size={15}/>Personen-CSV</a><a href={`/api/export?lift=${selected}&kind=telemetry`}><Icon name="download" size={15}/>Zustands-CSV</a></div></>
      </aside></div></>}
      <footer><span><span className="status-dot"/>20-ms-Simulationsschritt · {fleet.timing.missed_ticks} verpasst · maximal {fleet.timing.max_lag_ms.toFixed(1)} ms Verspätung</span><span>{bytes(fleet.disk_free_bytes)} frei · {number(fleet.buffer.acknowledged)} bestätigt · {number(dropped)} verworfen</span></footer>
    </>}</main><div className="copyright">Copyright © 2026 Jörg Harzmann · ELENA Aufzugslabor</div></div></div>;
}

createRoot(document.getElementById('root')).render(window.location.pathname.startsWith('/central')?<CentralApp/>:<App/>);
