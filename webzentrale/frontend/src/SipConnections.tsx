import { t } from "./i18n";
import {useState} from "react";
import {useQuery,useQueryClient} from "@tanstack/react-query";
import {Accordion,AccordionDetails,AccordionSummary,Alert,Box,Button,Checkbox,Chip,FormControlLabel,MenuItem,Paper,Stack,TextField,Typography} from "@mui/material";
import ExpandMore from "@mui/icons-material/ExpandMore";
import {api,post} from "./api";

type Draft={name:string;pbx_type:string;registration:boolean;registrar:string;server_port:number;domain:string;username:string;auth_username:string;auth_realm:string;password:string;transport:string;outbound_proxy:string;proxy_port:number;contact_user:string;from_user:string;from_domain:string;incoming_cidrs:string[];codecs:string[];srtp:boolean;expiration:number;number_mode:string;default_number:string;tls_ca:string;tls_client_cert:string;tls_client_key:string;tls_key_password:string;clear_secrets:string[]};
type Connection=Omit<Draft,"password"|"tls_ca"|"tls_client_cert"|"tls_client_key"|"tls_key_password"|"clear_secrets">&{id:string;endpoint:string;enabled:boolean;local_port:number;apply_state:string;apply_error:string;password_set:boolean;tls_ca_set:boolean;tls_client_cert_set:boolean;tls_client_key_set:boolean;tls_key_password_set:boolean;status?:{state:string;checked_at:string;next_registration_seconds?:number}};
export type SipList={connections:Connection[];management_ready:boolean;status_available:boolean;public_address:string};
const empty=():Draft=>({name:"",pbx_type:"cloud",registration:true,registrar:"",server_port:5061,domain:"",username:"",auth_username:"",auth_realm:"",password:"",transport:"tls",outbound_proxy:"",proxy_port:5061,contact_user:"",from_user:"",from_domain:"",incoming_cidrs:[],codecs:["alaw","ulaw"],srtp:false,expiration:300,number_mode:"request_uri",default_number:"",tls_ca:"",tls_client_cert:"",tls_client_key:"",tls_key_password:"",clear_secrets:[]});
const labels:Record<string,string>={registered:"Registriert",unregistered:"Nicht registriert / Anmeldung läuft",rejected:"Registrierung abgewiesen",disabled:"Deaktiviert",pending:"Übernahme ausstehend",error:"Übernahme fehlgeschlagen",unavailable:"Statusdienst nicht erreichbar",no_registration:"Aktiv – ohne Registrierung",not_loaded:"Registrierung nicht geladen",unknown:"Status unbekannt"};
export default function SipConnections({action}:{action:(fn:()=>Promise<unknown>,message:string)=>Promise<void>}){
 const query=useQuery({queryKey:["sip-connections"],queryFn:()=>api<SipList>("/telephony/sip-connections"),refetchInterval:5000});
 const cache=useQueryClient();const [draft,setDraft]=useState<Draft>(empty),[selected,setSelected]=useState<Connection|null>(null),[busy,setBusy]=useState(false),[changed,setChanged]=useState(false);
 function field<K extends keyof Draft>(key:K,value:Draft[K]){setDraft(d=>({...d,[key]:value}));setChanged(true);}
 function edit(c:Connection){setSelected(c);const d=empty();for(const key of Object.keys(d) as (keyof Draft)[]){if(key in c)(d as unknown as Record<string,unknown>)[key]=c[key as keyof Connection];}setDraft(d);setChanged(false);}
 async function refresh(){await cache.invalidateQueries({queryKey:["sip-connections"]});await cache.invalidateQueries({queryKey:["service-numbers"]});}
 async function save(activate:boolean){setBusy(true);try{await action(async()=>{const result=await api<Connection>("/telephony/sip-connections"+(selected?"/"+selected.id:""),{method:selected?"PUT":"POST",body:JSON.stringify({...draft,incoming_cidrs:draft.incoming_cidrs.map(x=>x.trim()).filter(Boolean)})});let current=result;if(activate)current=await post<Connection>(`/telephony/sip-connections/${result.id}/activation`,{enabled:true});edit(current);await refresh();if(current.apply_state==="error")throw new Error(current.apply_error);},activate?t("SIP-Anschluss gespeichert und Aktivierung angefordert"):t("SIP-Anschluss gespeichert"));}finally{setBusy(false);}}
 async function activation(c:Connection,enabled:boolean){setBusy(true);try{await action(async()=>{const result=await post<Connection>(`/telephony/sip-connections/${c.id}/activation`,{enabled});if(selected?.id===c.id&&!changed)edit(result);await refresh();if(result.apply_state==="error")throw new Error(result.apply_error);},enabled?t("Aktivierung angefordert"):t("Deaktivierung angefordert"));}finally{setBusy(false);}}
 function text(key:keyof Draft,label:string,help="",password=false){return <TextField fullWidth label={label} value={draft[key]} type={password?"password":"text"} autoComplete={password?"new-password":"off"} onChange={e=>field(key,e.target.value as never)} helperText={help}/>;}
 const current=query.data?.connections.find(x=>x.id===selected?.id)||selected;
 const status=(c:Connection)=>c.status?.state||(c.enabled?"pending":"disabled");
 return <Paper variant="outlined" sx={{p:{xs:2,md:3},mt:3}}><Typography variant="h6">{t("SIP-Anschlüsse")}</Typography>
 <Typography sx={{mt:1,mb:2}}>{t("Wähle die Betriebsart: Cloud-Hosting mit Cloud-TK oder lokales Hosting mit einer TK-Anlage im selben Netzwerk. In beiden Fällen meldet sich ELENA als SIP-Client an der TK an. Maßgeblich ist der Standort des Servers mit Asterisk. Anschließend ordnest du die eingehenden Rufnummern darunter den Operatoren zu.")}</Typography>
 {query.error&&<Alert severity="error">{t(query.error.message)}</Alert>}
 {query.data&&!query.data.management_ready&&<Alert severity="warning">{t("Die Anschlussverwaltung ist auf diesem Server noch nicht betriebsbereit. Zugangsdaten können gespeichert werden, sobald der Betriebsschlüssel eingerichtet ist; Aktivierung und Statusabfrage benötigen den Asterisk-Steuerdienst.")}</Alert>}
 {query.data?.management_ready&&!query.data.status_available&&<Alert severity="warning">{t("Der Registrierungsstatus kann gerade nicht von Asterisk abgefragt werden. Die Anzeige bestätigt derzeit keine Anmeldung.")}</Alert>}
 <Stack spacing={2} sx={{mt:2}}>
 {(query.data?.connections||[]).map(c=><Paper variant="outlined" sx={{p:2}} key={c.id}><Stack direction={{xs:"column",sm:"row"}} spacing={1} alignItems={{sm:"center"}}><Typography sx={{flex:1,fontWeight:700}}>{c.name} · {c.endpoint}</Typography><Chip label={t(labels[status(c)]||labels.unknown)} color={status(c)==="registered"?"success":status(c)==="rejected"||status(c)==="error"?"error":"default"}/><Button onClick={()=>edit(c)}>{t("Bearbeiten")}</Button><Button disabled={busy||!query.data?.management_ready} onClick={()=>activation(c,!c.enabled)}>{c.enabled?t("Deaktivieren"):t("Aktivieren")}</Button><Button disabled={busy||!query.data?.management_ready} onClick={()=>action(async()=>{await post(`/telephony/sip-connections/${c.id}/check`);await refresh();},t("Registrierungsstatus geprüft"))}>{t("Status prüfen")}</Button></Stack>
 <Typography variant="body2">{c.pbx_type==="cloud"?t("Cloud-Hosting mit Cloud-TK"):t("Lokales Hosting mit TK im selben Netzwerk")} · {c.registrar}:{c.server_port} · {c.transport.toUpperCase()} {t(" · Serverport ")}{c.local_port}</Typography>
 {c.status&&<Typography variant="caption">{t("Abfrage: ")}{new Date(c.status.checked_at).toLocaleString("de-DE")}{c.status.next_registration_seconds!=null&&c.enabled&&c.registration?t(" · Nächste Anmeldung in {0} s", {"0": c.status.next_registration_seconds}):""}</Typography>}
 {c.apply_error&&<Alert severity={c.apply_state==="waiting"?"info":"error"} sx={{mt:1}}>{c.apply_error}</Alert>}
 </Paper>)}
 <Box><Button variant="outlined" onClick={()=>{setSelected(null);setDraft(empty());setChanged(false);}}>{t("Neuen SIP-Anschluss anlegen")}</Button></Box>
 <Typography variant="subtitle1" fontWeight={700}>{selected?t("Anschluss bearbeiten: {0}", {"0": selected.endpoint}):t("Neuer SIP-Anschluss")}</Typography>
 {selected&&current?.enabled&&<Alert severity="info">{t("Gespeicherte Änderungen werden am aktiven Anschluss übernommen. Während eines Gesprächs wartet die Übernahme auf dessen Ende.")}</Alert>}
 <Box sx={{display:"grid",gridTemplateColumns:{xs:"1fr",md:"1fr 1fr"},gap:2}}>
 {text("name",t("Anschlussbezeichnung"))}
 <TextField select label={t("Betriebsart")} value={draft.pbx_type} onChange={e=>field("pbx_type",e.target.value)}><MenuItem value="cloud">{t("Cloud-Hosting mit Cloud-TK")}</MenuItem><MenuItem value="inhouse">{t("Lokales Hosting mit TK im selben Netzwerk")}</MenuItem></TextField>
 {text("registrar",t("Registrar / SIP-Server"),draft.pbx_type==="cloud"?t("Registrar der Cloud-TK aus den Anschlussunterlagen"):t("LAN-IP oder lokaler DNS-Name der TK-Anlage")) }
 <TextField label={t("SIP-Serverport")} type="number" value={draft.server_port} onChange={e=>field("server_port",Number(e.target.value))}/>
 <TextField select label={t("SIP-Transport")} value={draft.transport} onChange={e=>{field("transport",e.target.value);field("server_port",e.target.value==="tls"?5061:5060);field("proxy_port",e.target.value==="tls"?5061:5060);}}><MenuItem value="tls">TLS</MenuItem><MenuItem value="tcp">TCP</MenuItem><MenuItem value="udp">UDP</MenuItem></TextField>
 <TextField select label={t("Anschlussmodus")} value={draft.registration?"register":"ip"} onChange={e=>field("registration",e.target.value==="register")}><MenuItem value="register">{t("Mit SIP-Registrierung")}</MenuItem><MenuItem value="ip">{t("IP-Anschluss ohne Registrierung")}</MenuItem></TextField>
 {text("username",t("SIP-Benutzername"))}
 {text("password",t("SIP-Passwort"),selected?.password_set?t("Gespeichert. Leer lassen, um es beizubehalten."):t("Passwort des eigenen ELENA-SIP-Kontos"),true)}
 {text("domain",t("SIP-Domain / Anmeldedomain"),t("Leer = Registrar"))}
 {text("auth_username",t("Authentifizierungsname"),t("Leer = SIP-Benutzername"))}
 </Box>
 {draft.pbx_type==="cloud"?<Alert severity="info">{t("Cloud-Hosting mit Cloud-TK: Webportal und Asterisk laufen auf dem Cloud-Server. Verwende die SIP-Zugangsdaten deiner Cloud-TK sowie deren Vorgaben für Transport, Audio und eingehende Quellnetze.")}</Alert>:<Alert severity="info">{t("Lokales Hosting mit TK im selben Netzwerk: Webportal und Asterisk laufen lokal beim Betreiber, beispielsweise zusammen mit einer be.IP plus. Trage die LAN-Adresse der TK ein. Am Server müssen passende LAN-Adressen für SIP und Audio eingerichtet sein. Ein Browser-PC im Kundennetz allein erfüllt diese Voraussetzung nicht.")}</Alert>}
 <TextField label={t("Zulässige eingehende Anbieter-/TK-IP-Netze")} multiline minRows={2} value={draft.incoming_cidrs.join("\n")} onChange={e=>field("incoming_cidrs",e.target.value.split(/[,\n]/))} helperText={draft.pbx_type==="cloud"?t("Eingehende IPv4-Quellnetze der Cloud-TK aus den Anschlussunterlagen, eines pro Zeile."):t("LAN-IP der TK als /32 oder das tatsächlich verwendete SIP-Quellnetz, eines pro Zeile.")}/>
 <Box sx={{display:"grid",gridTemplateColumns:{xs:"1fr",md:"1fr 1fr"},gap:2}}>
 <TextField select label={t("Eingehende Rufnummer bestimmen")} value={draft.number_mode} onChange={e=>field("number_mode",e.target.value)}><MenuItem value="request_uri">{t("Aus dem SIP-Rufziel")}</MenuItem><MenuItem value="fixed">{t("Feste Servicerufnummer")}</MenuItem></TextField>
 {text("default_number",t("Standard-Servicerufnummer"),t("Bei festem Ziel erforderlich, sonst Ersatz für die SIP-Kontokennung; z. B. +49301234567"))}
 </Box>
 <Accordion><AccordionSummary expandIcon={<ExpandMore/>}>{t("Erweiterte Anschlussparameter")}</AccordionSummary><AccordionDetails><Stack spacing={2}>
 <Box sx={{display:"grid",gridTemplateColumns:{xs:"1fr",md:"1fr 1fr"},gap:2}}>
 {text("outbound_proxy",t("Outbound-Proxy"),t("Optionaler Hostname ohne Protokoll und Port"))}
 <TextField label={t("Outbound-Proxyport")} type="number" value={draft.proxy_port} onChange={e=>field("proxy_port",Number(e.target.value))}/>
 {text("auth_realm",t("Authentifizierungs-Realm"),t("Leer = beliebiger vom Server angebotener Realm"))}
 {text("contact_user",t("Contact-Benutzer"),t("Leer = automatisch vergebene Anschlusskennung"))}
 {text("from_user",t("From-Benutzer"),t("Optional nach Anschlussvorgabe"))}
 {text("from_domain",t("From-Domain"),t("Optional nach Anschlussvorgabe"))}
 <TextField label={t("Registrierungsintervall in Sekunden")} type="number" value={draft.expiration} onChange={e=>field("expiration",Number(e.target.value))}/>
 <TextField select label={t("Audio-Codecs")} value={draft.codecs.join(",")} onChange={e=>field("codecs",e.target.value.split(","))}><MenuItem value="alaw,ulaw">{t("G.711 A-law und µ-law")}</MenuItem><MenuItem value="alaw">G.711 A-law</MenuItem><MenuItem value="ulaw">G.711 µ-law</MenuItem></TextField>
 </Box>
 <FormControlLabel control={<Checkbox checked={draft.srtp} onChange={e=>field("srtp",e.target.checked)}/>} label={t("Audio mit SRTP/SDES verschlüsseln (nach Anschlussvorgabe)")}/>
 {draft.transport==="tls"&&<><Typography>{t("TLS prüft das Serverzertifikat. Ohne eigene CA wird der Zertifikatsspeicher des Servers verwendet.")}</Typography>
 {([['tls_ca',t("CA-Zertifikat")],['tls_client_cert',t("Client-Zertifikat")],['tls_client_key',t("Privater Client-Schlüssel")]] as const).map(([key,label])=><Box key={key}><Button component="label" variant="outlined">{label} {t(" als PEM importieren")}<input hidden type="file" accept=".pem,.crt,.cer,.key" onChange={async e=>{const file=e.target.files?.[0];if(file){if(file.size>65536){await action(async()=>{throw new Error(t("Die PEM-Datei ist zu groß"));},"");return;}field(key,await file.text());}e.target.value="";}}/></Button><Typography variant="caption" sx={{ml:1}}>{draft[key]?t("Neue Datei bereit"):selected?.[`${key}_set`]?t("Gespeichert"):t("Keine eigene Datei")}</Typography><FormControlLabel control={<Checkbox checked={draft.clear_secrets.includes(key)} onChange={e=>field("clear_secrets",e.target.checked?[...draft.clear_secrets,key]:draft.clear_secrets.filter(x=>x!==key))}/>} label={t("Gespeicherte Datei entfernen")}/></Box>)}
 {text("tls_key_password",t("Passwort des privaten Client-Schlüssels"),selected?.tls_key_password_set?t("Gespeichert; leer = beibehalten"):t("Nur bei verschlüsseltem privaten Schlüssel"),true)}
 <FormControlLabel control={<Checkbox checked={draft.clear_secrets.includes("tls_key_password")} onChange={e=>field("clear_secrets",e.target.checked?[...draft.clear_secrets,"tls_key_password"]:draft.clear_secrets.filter(x=>x!=="tls_key_password"))}/>} label={t("Gespeichertes Schlüsselpasswort entfernen")}/>
 </>}
 </Stack></AccordionDetails></Accordion>
 <Alert severity="info">{t("„Registriert“ bestätigt die SIP-Anmeldung. Prüfe danach einen eingehenden Anruf und Sprache in beide Richtungen. Der Anschluss verwendet serverseitig einen Port aus 15060–15084; SIP und Audio müssen zwischen Asterisk und der gewählten TK erreichbar sein.")}</Alert>
 <Stack direction={{xs:"column",sm:"row"}} spacing={2}><Button variant="outlined" disabled={busy||!draft.name||!draft.registrar} onClick={()=>save(false)}>{t("Anschluss speichern")}</Button><Button variant="contained" disabled={busy||!draft.name||!draft.registrar||!query.data?.management_ready} onClick={()=>save(true)}>{t("Speichern und aktivieren")}</Button></Stack>
 </Stack></Paper>;
}
