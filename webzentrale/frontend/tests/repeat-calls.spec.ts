// Copyright (c) 2026 Jörg Harzmann. Browser teardown ordering and fresh microphone capture across repeat calls.
import {test,expect} from '@playwright/test';
test.use({launchOptions:{args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required']},permissions:['microphone']});

test('hangup reaches the complete server call before local SIP teardown; a second call captures live audio',async({page})=>{
 test.setTimeout(90000);
 const events:string[]=[];const ready:string[]=[];let identity='repeat-first',fail=true;
 let mode='pause';const queue:any[]=[];
 const stamp=new Date().toISOString();
 await page.route('**/node_modules/.vite/deps/sip__js_lib_platform_web.js*',route=>route.fulfill({contentType:'text/javascript',body:`
 export const defaultSessionDescriptionHandlerFactory=f=>f;
 export class SimpleUser {
  constructor(url,options){this.options=options;window.testPhone=this;window.testTracks=[];}
  async connect(){} async disconnect(){} async register(){this.options.delegate.onRegistered();}
  async unregister(){this.options.delegate.onUnregistered();}
  async answer(){this.pc=new EventTarget();this.pc.connectionState='new';this.stream=await this.options.userAgentOptions.sessionDescriptionHandlerFactory({audio:true},{peerConnection:this.pc});window.testTracks.push(this.stream.getAudioTracks()[0]);this.options.delegate.onCallAnswered();}
  async hangup(){window.localHangups=(window.localHangups||0)+1;this.stream?.getTracks().forEach(t=>t.stop());this.options.delegate.onCallHangup();}
  mute(){} unmute(){}
 }
 `}));
 await page.route('**/api/v1/telephony/profile',route=>route.fulfill({json:{configured:true,websocket:'wss://local-test.invalid/sip',uri:'sip:operator@test.invalid',username:'fixture',password:'test-only',ice_servers:[]}}));
 await page.route('**/api/v1/operators/workspace',route=>route.fulfill({json:{operators:[{subject:'pilot-admin',display_name:'Pilot Administration',endpoint:'operator01',configured:true,logged_in:true,phone_registered:true,status:mode,audio_ready:true,active_calls:[],pending_calls:[],reserved_call_id:null,last_seen:stamp}],queue,sessions:[],runtime_known:true,presence_seconds:45,server_time:stamp}}));
 await page.route('**/api/v1/operators/lease',route=>route.fulfill({json:{phone_claimed:true}}));
 await page.route('**/api/v1/operators/heartbeat',route=>{mode=route.request().postDataJSON().mode;return route.fulfill({json:{phone_claimed:true}});});
 await page.route('**/api/v1/operators/queue/repeat-second/connect',async route=>{
  expect(mode).toBe('available');await route.fulfill({json:{accepted:true}});
  await page.evaluate(()=>(window as any).testPhone.options.delegate.onCallReceived());
 });
 await page.route('**/api/v1/telephony/incoming',route=>route.fulfill({json:{kind:'alarm',call_id:identity,incident_id:identity}}));
 await page.route('**/api/v1/incidents/repeat-*',route=>route.fulfill({json:{id:identity,category:'alarm',title:'Repeat-call test',status:'speaking',created_at:stamp,notes:[],history:[],calls:[]}}));
 await page.route('**/api/v1/calls/*/media-ready',async route=>{ready.push(identity);await route.fulfill({json:{accepted:true}});});
 await page.route('**/api/v1/calls/*/hangup',async route=>{
  events.push(new URL(route.request().url()).pathname);
  expect(await page.evaluate(()=>(window as any).localHangups||0)).toBe(identity==='repeat-first'?0:1);
  await route.fulfill({status:fail?503:200,json:fail?{detail:'Telefoniedienst nicht erreichbar'}:{accepted:true}});
 });
 await page.goto('/');
 await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);
 await page.getByRole('button',{name:'Entwicklungsumgebung öffnen',exact:true}).click();
 await page.getByRole('button',{name:'Headset prüfen',exact:true}).click();
 const audio=page.getByRole('dialog',{name:'Headset & Audio prüfen',exact:true});
 await audio.getByRole('button',{name:'Mikrofon testen / Geräte erkennen',exact:true}).click();
 await audio.getByLabel('Mein ausgewähltes Mikrofon reagiert auf Sprache').check();
 await audio.getByRole('button',{name:'Pegeltest beenden',exact:true}).click();
 await audio.getByRole('button',{name:'Testton auf gewählter Ausgabe abspielen',exact:true}).click();
 await audio.getByLabel('Ich habe den Testton im gewünschten Headset gehört').check();
 await audio.getByRole('button',{name:'Schließen',exact:true}).click();
 await page.getByRole('button',{name:'Telefon verbinden',exact:true}).click();
 await expect(page.getByRole('button',{name:'Telefon registriert',exact:true})).toBeVisible();
 for(const call of ['repeat-first','repeat-second']){
  identity=call;
  if(call==='repeat-first')await page.evaluate(()=>(window as any).testPhone.options.delegate.onCallReceived());
  else {
   await page.getByRole('button',{name:'Operatoren & Notrufe',exact:true}).click();
   queue.push({id:call,title:'Second queued call',category:'alarm',status:'new',assigned_to:null,created_at:stamp,call_id:call,call_state:'waiting',call_kind:'alarm'});
   const take=page.getByRole('button',{name:'Nachbearbeitung beenden und Gespräch übernehmen',exact:true});
   await expect(take).toBeEnabled({timeout:15000});await take.click();
  }
  await page.getByRole('button',{name:'Gespräch annehmen',exact:true}).click();
  await expect(page.getByRole('button',{name:'Vorgang schließen',exact:true})).toBeVisible();
  expect(ready).not.toContain(call);
  await page.evaluate(()=>{const pc=(window as any).testPhone.pc;pc.connectionState='connected';pc.dispatchEvent(new Event('connectionstatechange'));});
  await expect.poll(()=>ready.includes(call)).toBe(true);
  expect(await page.evaluate(()=>(window as any).testTracks.at(-1).readyState)).toBe('live');
  await page.getByRole('button',{name:'Vorgang schließen',exact:true}).click();
  await page.getByRole('button',{name:'Auflegen',exact:true}).click();
  if(fail){
   await expect(page.getByText('Telefoniedienst nicht erreichbar',{exact:true})).toBeVisible();
   await expect(page.getByRole('button',{name:'Auflegen',exact:true})).toBeVisible();
   expect(await page.evaluate(()=>(window as any).testTracks[0].readyState)).toBe('live');
   fail=false;await page.getByRole('button',{name:'Auflegen',exact:true}).click();
  }
  await expect(page.getByRole('button',{name:'Auflegen',exact:true})).toHaveCount(0);
  if(call==='repeat-second')await page.getByRole('button',{name:'Wieder verfügbar',exact:true}).click();
 }
 expect(events).toEqual(['/api/v1/calls/repeat-first/hangup','/api/v1/calls/repeat-first/hangup','/api/v1/calls/repeat-second/hangup']);
 expect(await page.evaluate(()=>{const t=(window as any).testTracks;return t.length===2&&t[0].id!==t[1].id&&t.every((x:any)=>x.readyState==='ended');})).toBe(true);
});
