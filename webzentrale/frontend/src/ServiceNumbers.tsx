import {useState} from "react";
import {useQuery} from "@tanstack/react-query";
import {Alert,Box,Button,Checkbox,FormControlLabel,MenuItem,Paper,Stack,TextField,Typography} from "@mui/material";
import type {SipList} from "./SipConnections";
import {api,post} from "./api";
type Route={id:string;endpoint:string;phone_number:string;name:string;operators:string[];enabled:boolean};
// A service route pairs its called number with an ordered list of personal operator seats.
export default function ServiceNumbers({action}:{action:(fn:()=>Promise<unknown>,message:string)=>Promise<void>}){
 const data=useQuery({queryKey:["service-numbers"],queryFn:()=>api<{numbers:Route[];operators:{endpoint:string;name:string}[]}>("/telephony/service-numbers")});
 const connections=useQuery({queryKey:["sip-connections"],queryFn:()=>api<SipList>("/telephony/sip-connections")});
 const [name,setName]=useState(""),[number,setNumber]=useState(""),[endpoint,setEndpoint]=useState("service01"),[operators,setOperators]=useState<string[]>([]),[enabled,setEnabled]=useState(true);
 return <Paper variant="outlined" sx={{p:3,mt:3}}><Typography variant="h6">Servicerufnummern</Typography>
 <Alert severity="info" sx={{my:2}}>Richte die öffentliche Servicerufnummer in deiner Cloud-TK oder deiner lokalen TK ein und leite sie auf den ELENA-SIP-Teilnehmer. Hier wählst du den oben angelegten SIP-Anschluss und die persönlichen Operatorplätze aus. ELENA-Geräte über Internet benötigen keine Servicerufnummer.</Alert>
 {data.error&&<Alert severity="error">{data.error.message}</Alert>}
 <Stack spacing={2}>
 {(data.data?.numbers||[]).map(route=><Button key={route.id} variant="outlined" sx={{justifyContent:"flex-start"}} onClick={()=>{setName(route.name);setNumber(route.phone_number);setEndpoint(route.endpoint);setOperators(route.operators);setEnabled(route.enabled);}}>{route.name} · {route.phone_number} · {route.enabled?"aktiv":"deaktiviert"}</Button>)}
 <TextField label="Bezeichnung" value={name} onChange={e=>setName(e.target.value)}/>
 <TextField label="Eingehende Servicerufnummer" helperText="Im vom Anbieter übermittelten Format, z. B. mit +49. Keine Rufnummernbuchung durch diese Eingabe." value={number} onChange={e=>setNumber(e.target.value)}/>
 <TextField select label="Serverseitiger SIP-Anschluss" helperText="Den oben eingerichteten Anschluss auswählen." value={endpoint} onChange={e=>setEndpoint(e.target.value)}>{Array.from(new Set([endpoint,...(connections.data?.connections||[]).map(c=>c.endpoint)])).map(e=><MenuItem key={e} value={e}>{connections.data?.connections.find(c=>c.endpoint===e)?.name||"Manuell eingerichteter Anschluss"} ({e})</MenuItem>)}</TextField>
 <TextField select label="Operatoren in Rufreihenfolge" slotProps={{select:{multiple:true}}} value={operators} onChange={e=>setOperators(typeof e.target.value==="string"?e.target.value.split(","):e.target.value)}>
 {(data.data?.operators||[]).map(operator=><MenuItem key={operator.endpoint} value={operator.endpoint}>{operator.name} ({operator.endpoint})</MenuItem>)}
 </TextField>
 <FormControlLabel control={<Checkbox checked={enabled} onChange={e=>setEnabled(e.target.checked)}/>} label="Rufnummer aktiv"/>
 <Typography variant="body2">Freie verbundene Operatorplätze werden nacheinander gerufen. Serviceanrufe enthalten Anrufernummer und Servicerufnummer; eine Anlagenidentifikation erfolgt dadurch nicht.</Typography>
 <Box><Button variant="contained" disabled={!name||!number||!operators.length} onClick={()=>action(async()=>{await post("/telephony/service-numbers",{name,phone_number:number,endpoint,operators,enabled});await data.refetch();},"Servicerufnummer gespeichert")}>Zuordnung speichern</Button></Box>
 </Stack></Paper>;
}
