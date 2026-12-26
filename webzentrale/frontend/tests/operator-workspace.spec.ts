// Copyright (c) 2026 Jörg Harzmann. Simulated browser audio checks are separate from physical headset acceptance.
import {test,expect,type Page} from '@playwright/test';
test.use({launchOptions:{args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required']},permissions:['microphone']});

const operator={subject:'pilot-admin',display_name:'Pilot Administration',endpoint:'operator01',configured:true,logged_in:true,phone_registered:false,status:'pause',active_calls:[],pending_calls:[],reserved_call_id:null,audio_ready:false,last_seen:new Date().toISOString()};
async function login(page:Page){await page.goto('/');await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);await page.getByRole('button',{name:'Entwicklungsumgebung öffnen'}).click();await expect(page.getByRole('heading',{name:'Deine Zentrale im Überblick'})).toBeVisible();}

test('Audio test requires microphone response and explicit output confirmation; registration remains separate',async({page})=>{
 test.setTimeout(60000);
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.route('**/api/v1/operators/workspace',route=>route.fulfill({json:{operators:[operator],queue:[],sessions:[],runtime_known:true,presence_seconds:45,server_time:new Date().toISOString()}}));
 await login(page);
 await page.getByRole('button',{name:'Headset prüfen',exact:true}).click();
 let dialog=page.getByRole('dialog',{name:'Headset & Audio prüfen',exact:true});
 await expect(dialog.getByLabel('Mein ausgewähltes Mikrofon reagiert auf Sprache')).toBeDisabled();
 await expect(dialog.getByLabel('Ich habe den Testton im gewünschten Headset gehört')).toBeDisabled();
 await dialog.getByRole('button',{name:'Mikrofon testen / Geräte erkennen',exact:true}).click();
 await expect(dialog.getByLabel('Mein ausgewähltes Mikrofon reagiert auf Sprache')).toBeEnabled({timeout:15000});
 await dialog.getByLabel('Mein ausgewähltes Mikrofon reagiert auf Sprache').check();
 await dialog.getByRole('button',{name:'Pegeltest beenden',exact:true}).click();
 await dialog.getByRole('button',{name:'Testton auf gewählter Ausgabe abspielen',exact:true}).click();
 await dialog.getByLabel('Ich habe den Testton im gewünschten Headset gehört').check();
 await expect(dialog.getByText('Audio geprüft',{exact:true})).toBeVisible();
 await dialog.getByRole('button',{name:'Schließen',exact:true}).click();
 await expect(page.getByRole('button',{name:'Headset geprüft',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Telefon verbinden',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Operatoren & Notrufe',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Operatoren & Notrufwarteschlange',exact:true});
 await expect(dialog).toContainText('Pilot Administration');
 await dialog.getByRole('combobox',{name:'Meine Verfügbarkeit',exact:true}).click();
 await expect(page.getByRole('option',{name:'Verfügbar',exact:true})).toBeDisabled();
 await page.keyboard.press('Escape');
 await page.setViewportSize({width:390,height:844});
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.screenshot({path:'webzentrale/reports/operator-workspace/mobile-console.png',fullPage:true});
 await dialog.getByRole('button',{name:'Schließen',exact:true}).click();
 await page.setViewportSize({width:1440,height:1000});
 await page.getByRole('combobox',{name:'Sprache',exact:true}).click();await page.getByRole('option',{name:'English',exact:true}).click();
 await page.getByRole('button',{name:'Headset checked',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Check headset & audio',exact:true});
 await expect(dialog.getByRole('combobox',{name:'Microphone',exact:true})).toBeVisible();
 await page.screenshot({path:'webzentrale/reports/operator-workspace/audio-english.png',fullPage:true});
 await dialog.getByRole('button',{name:'Close',exact:true}).click();
 await page.evaluate(()=>navigator.mediaDevices.dispatchEvent(new Event('devicechange')));
 await expect(page.getByRole('button',{name:'Check headset',exact:true})).toBeVisible();
 await page.getByRole('combobox',{name:'Language',exact:true}).click();await page.getByRole('option',{name:'Deutsch',exact:true}).click();
 expect(errors).toEqual([]);
});

test('A new server alarm opens a popup across pages, persists in the queue, and cannot be connected from an unready tab',async({page})=>{
 const queue:any[]=[];
 await page.route('**/api/v1/incidents/simulated-emergency',route=>route.fulfill({json:{id:'simulated-emergency',title:'E2E Notruf – Simulation',category:'alarm',status:'new',created_at:new Date().toISOString(),notes:[],history:[],calls:[]}}));
 await page.route('**/api/v1/operators/workspace',route=>route.fulfill({json:{operators:[{...operator,status:'available',phone_registered:true,audio_ready:true}],queue,sessions:[],runtime_known:true,presence_seconds:45,server_time:new Date().toISOString()}}));
 await login(page);
 await page.getByRole('button',{name:'Geräteübersicht',exact:true}).click();
 queue.push({id:'simulated-emergency',title:'E2E Notruf – Simulation',category:'alarm',status:'new',assigned_to:null,created_at:new Date(Date.now()-90000).toISOString(),asset_id:null,asset_name:'Testkabine',customer_name:'Lokaler Testkunde',address:'LOCAL TEST ONLY',call_id:'test-call',call_state:'waiting',call_kind:'alarm'});
 const alert=page.getByRole('dialog',{name:'Offene Notrufe benötigen Bearbeitung',exact:true});
 await expect(alert).toBeVisible({timeout:15000});
 await expect(alert.getByText(/E2E Notruf/)).toBeVisible();
 await alert.getByRole('button',{name:'Warteschlange öffnen',exact:true}).click();
 const console=page.getByRole('dialog',{name:'Operatoren & Notrufwarteschlange',exact:true});
 const row=console.getByRole('article',{name:'E2E Notruf – Simulation',exact:true});
 await expect(row).toContainText('Sprachverbindung wartet');
 await expect(row.getByRole('button',{name:'Gespräch übernehmen und verbinden',exact:true})).toBeDisabled();
 await expect(row.getByText('Noch nicht übernommen',{exact:true})).toBeVisible();
 await page.screenshot({path:'webzentrale/reports/operator-workspace/shared-queue.png',fullPage:true});
 await row.getByRole('button',{name:'Vorgang öffnen',exact:true}).click();
 // Viewing the queue acknowledges the local popup without claiming or closing the incident.
 await expect(alert).not.toBeVisible();
 await expect(page.getByRole('button',{name:'Vorgang schließen',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Vorgang schließen',exact:true}).click();
 await page.getByRole('button',{name:'Operatoren & Notrufe',exact:true}).click();
 await expect(row).toBeVisible();
 await console.getByRole('button',{name:'Schließen',exact:true}).click();
 await expect(alert).not.toBeVisible();
 queue[0]={...queue[0],call_id:'new-test-call',updated_at:new Date().toISOString()};
 await expect(alert).toBeVisible({timeout:15000});
 await alert.getByRole('button',{name:'Hinweis schließen',exact:true}).click();
 await page.reload();
 await expect(alert).toBeVisible();
 await expect(alert.getByText(/E2E Notruf/)).toBeVisible();
});
