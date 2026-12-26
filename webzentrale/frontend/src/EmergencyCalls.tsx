// Copyright (c) 2026 Jörg Harzmann. Persistent emergency queue, open case management and paged completed history.
import {useEffect,useState} from 'react';
import {useQuery} from '@tanstack/react-query';
import {Alert,Box,Button,Chip,MenuItem,Paper,Stack,Tab,Tabs,TextField,Typography} from '@mui/material';
import {api,type Asset,type Device,type Customer,type Incident,type Call,type Me} from './api';
import {type WorkspaceState} from './OperatorConsole';
import {getLocale,t} from './i18n';
import ArchiveDashboard from './ArchiveDashboard';
const labels:Record<string,string>={new:'Neu',assigned:'Übernommen',speaking:'Im Gespräch',intervention:'Intervention',rescued:'Befreiung bestätigt',closed:'Abgeschlossen',false_alarm:'Fehlalarm',identifying:'P100-Identifikation läuft',waiting:'Sprachverbindung wartet',connecting:'Audio wird verbunden',connected:'Sprachverbindung aktiv',ended:'Kein aktives Gespräch',interrupted:'Gespräch unterbrochen'};
const categories:Record<string,string>={alarm:'Notruf',identity:'Anruferidentifikation',check_overdue:'Kontrollruf überfällig',fault:'Technische Störung'};
const stamp=(v?:string)=>v?new Intl.DateTimeFormat(getLocale(),{dateStyle:'short',timeStyle:'short',timeZone:'Europe/Berlin'}).format(new Date(v)):'–';
export default function EmergencyCalls({assets,devices,customers,dispatcher,onIncident,onQueue,onConnect}:{assets:Asset[];devices:Device[];customers:Customer[];dispatcher:boolean;onIncident:(id:string)=>void;onQueue:()=>void;onConnect:(id:string)=>void}){
 const [view,setView]=useState('queue'),[offset,setOffset]=useState(0),[search,setSearch]=useState(''),[customer,setCustomer]=useState(''),[category,setCategory]=useState('');
 useEffect(()=>setOffset(0),[view,search,customer,category]);
 const me=useQuery({queryKey:['me'],queryFn:()=>api<Me>('/me')});
 const workspace=useQuery({queryKey:['operator-workspace'],queryFn:()=>api<WorkspaceState>('/operators/workspace'),enabled:dispatcher,refetchInterval:5000});
 const cases=useQuery({queryKey:['emergency-cases',view,offset,search,customer,category],queryFn:()=>api<Incident[]>(`/incidents?limit=100&offset=${offset}&queue_only=${view==='queue'}&closed_only=${view==='closed'}&q=${encodeURIComponent(search)}${customer?'&customer_id='+encodeURIComponent(customer):''}${category?'&category='+category:''}`),enabled:view!=='checks'&&view!=='archive',refetchInterval:5000});
 const checkLog=useQuery({queryKey:['check-call-log',offset,search,customer],queryFn:()=>api<Call[]>(`/calls?kind=check&limit=100&offset=${offset}&q=${encodeURIComponent(search)}${customer?'&customer_id='+encodeURIComponent(customer):''}`),enabled:view==='checks',refetchInterval:5000});
 const calls=useQuery({queryKey:['calls'],queryFn:()=>api<Call[]>('/calls'),refetchInterval:5000});
 const own=workspace.data?.operators.find(row=>row.subject===me.data?.subject);
 const available=!!workspace.data?.runtime_known&&!!own?.audio_ready&&!!own?.phone_registered&&!!own?.logged_in&&['available','after_call'].includes(own.status);
 const rows=cases.data||[];
 return <Stack spacing={2}>
  <Tabs value={view} onChange={(_,value)=>setView(value)} aria-label={t('Vorgangsansicht')} variant="scrollable">
   <Tab value="queue" label={t('Warteschlange')}/><Tab value="open" label={t('Offene Vorgänge')}/><Tab value="closed" label={t('Abgeschlossene Vorgänge')}/><Tab value="checks" label={t('Kontrollrufprotokoll')}/><Tab value="archive" label={t('Archiv & Wartungen')}/>
  </Tabs>
  {view==='archive'?<ArchiveDashboard assets={assets} devices={devices} customers={customers}/>:<>
  <Stack direction={{xs:'column',md:'row'}} gap={2}>
   <TextField fullWidth size="small" label={t('Vorgang, Gerät oder Anlage suchen')} value={search} onChange={event=>setSearch(event.target.value)}/>
   {view!=='checks'&&<TextField select size="small" label={t('Vorgangsart')} value={category} onChange={event=>setCategory(event.target.value)} sx={{minWidth:210}}><MenuItem value="">{t('Alle Vorgangsarten')}</MenuItem>{Object.entries(categories).map(([key,label])=><MenuItem key={key} value={key}>{t(label)}</MenuItem>)}</TextField>}
   <TextField select size="small" label={t('Kunde')} value={customer} onChange={event=>setCustomer(event.target.value)} sx={{minWidth:240}}>
    <MenuItem value="">{t('Alle freigegebenen Kunden')}</MenuItem>{customers.map(row=><MenuItem key={row.id} value={row.id}>{row.name}</MenuItem>)}
   </TextField>
   {dispatcher&&<Button onClick={onQueue}>{t('Operatoren & Notrufwarteschlange')}</Button>}
  </Stack>
  <Alert severity="info">{t('Gesprächszustand und Vorgangsabschluss werden getrennt angezeigt. Ein Gesprächsende schließt den Vorgang nicht ab; ein Vorgangsabschluss beinhaltet Auflegen.')}</Alert>
  {view==='checks'&&<Alert severity="info">{t('Gültige Kontrollrufe werden protokolliert. Überfällige Kontrollrufe werden als eigene Vorgänge bearbeitet.')}</Alert>}
  {view!=='checks'&&cases.error&&<Alert severity="error">{t(cases.error.message)}</Alert>}
  {view==='checks'&&checkLog.error&&<Alert severity="error">{t(checkLog.error.message)}</Alert>}
  {view!=='checks'&&!cases.isPending&&!rows.length&&<Typography>{t(view==='closed'?'Keine abgeschlossenen Vorgänge.':view==='queue'?'Keine wartenden Vorgänge.':'Keine offenen Vorgänge.')}</Typography>}
  {view!=='checks'&&rows.map(row=>{
   const asset=assets.find(a=>a.id===row.asset_id),device=devices.find(d=>d.id===row.device_id),queue=workspace.data?.queue.find(item=>item.id===row.id);
   const call=(calls.data||[]).find(call=>call.incident_id===row.id&&!call.ended_at&&['identifying','waiting','connecting','connected'].includes(call.state));
   const state=queue?.call_state||call?.state||'ended',callId=queue?.call_id||call?.id;
   const canConnect=available&&state==='waiting'&&!!callId&&(!row.assigned_to||row.assigned_to===me.data?.subject);
   return <Paper component="article" aria-label={row.title} key={row.id} variant="outlined" sx={{p:2}}><Stack spacing={1}>
    <Typography variant="h6">{row.title}</Typography><Typography variant="body2">{[customers.find(c=>c.id===asset?.customer_id)?.name,asset?.name,device?.name].filter(Boolean).join(' · ')}</Typography>
    <Typography variant="caption">{stamp(row.created_at)} · {asset?.address}</Typography>
    <Stack direction="row" gap={1} flexWrap="wrap"><Chip size="small" label={t(categories[row.category]||row.category)}/><Chip size="small" label={`${t('Vorgang')}: ${t(row.category==='check_overdue'&&row.status==='intervention'?'In Prüfung':labels[row.status==='speaking'&&state!=='connected'?'assigned':row.status]||row.status)}`}/><Chip size="small" color={state==='connected'?'success':'default'} label={t(labels[state]||state)}/></Stack>
    {row.resolution&&<Typography variant="body2">{row.resolution}</Typography>}
    <Stack direction="row" gap={1} flexWrap="wrap"><Button variant="outlined" onClick={()=>onIncident(row.id)}>{t('Vorgang öffnen')}</Button>
     {dispatcher&&view!=='closed'&&state==='waiting'&&<Button variant="contained" disabled={!canConnect} onClick={()=>onConnect(callId!)}>{t(own?.status==='after_call'?'Nachbearbeitung beenden und Gespräch übernehmen':'Gespräch übernehmen und verbinden')}</Button>}
    </Stack>
    {dispatcher&&view!=='closed'&&state==='waiting'&&!canConnect&&<Typography variant="caption">{t(!available?'Arbeitsplatz nicht bereit. Telefon, Headset und Verfügbarkeit in der Operatorübersicht prüfen.':'Vorgang wird bereits von einer anderen Person bearbeitet.')}</Typography>}
   </Stack></Paper>;
  })}
  {view==='checks'&&!checkLog.isPending&&!checkLog.data?.length&&<Typography>{t('Keine protokollierten Kontrollrufe.')}</Typography>}
  {view==='checks'&&checkLog.data?.map(call=>{const device=devices.find(d=>d.id===call.device_id),asset=assets.find(a=>a.id===device?.asset_id);return <Paper component="article" aria-label={`${t('Kontrollruf')} ${device?.name||call.id}`} key={call.id} variant="outlined" sx={{p:2}}><Stack spacing={1}><Typography variant="h6">{t('Kontrollruf')} · {device?.name||call.id}</Typography><Typography variant="body2">{[customers.find(c=>c.id===asset?.customer_id)?.name,asset?.name,asset?.address].filter(Boolean).join(' · ')}</Typography><Typography variant="caption">{t('Rufbeginn')}: {stamp(call.created_at)}</Typography><Chip size="small" label={t('Gültiger Kontrollruf empfangen')}/>{call.incident_id&&<Button onClick={()=>onIncident(call.incident_id!)}>{t('Vorgang öffnen')}</Button>}</Stack></Paper>})}
  <Box><Button disabled={!offset} onClick={()=>setOffset(value=>Math.max(0,value-100))}>{t('Zurück')}</Button><Typography component="span" variant="caption">{t('Seite {0}',{'0':offset/100+1})}</Typography><Button disabled={((view==='checks'?checkLog.data:cases.data)?.length||0)<100} onClick={()=>setOffset(value=>value+100)}>{t('Weiter')}</Button></Box>
 </>}
 </Stack>;
}
