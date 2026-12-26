// Copyright (c) 2026 Jörg Harzmann. Strict SIP contact parsing and one-step terminal incident workflow.
import {test,expect} from '@playwright/test';
import {Grammar} from 'sip.js/lib/grammar/index.js';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';

test('PBX hostname yields a SIP contact accepted by the actual browser grammar',()=>{
 expect(Grammar.parse('<sip:asterisk@36303ae8a902:5060;transport=ws>','Contact')).toBe(-1);
 const compose=readFileSync(resolve('webzentrale/compose.yaml'),'utf8');
 const host=/asterisk:\s*\n\s*hostname:\s*(\S+)/.exec(compose)![1];
 expect(Grammar.parse(`<sip:asterisk@${host}:5060;transport=ws>`,'Contact')).not.toBe(-1);
});

for(const [action,label] of [['rescued','Befreiung bestätigt'],['false_alarm','Fehlalarm']] as const){
 test(`${label} records the action, closes the drawer and remains accessible in call history`,async({page})=>{
  const identity='local-workflow-'+action,stamp=new Date().toISOString();
  const detail:any={id:identity,category:'alarm',title:'E2E Vorgang '+action,status:'assigned',assigned_to:'pilot-admin',created_at:stamp,resolution:'',notes:[],calls:[],history:[]};
  await page.route('**/api/v1/operators/workspace',route=>route.fulfill({json:{operators:[],queue:[],sessions:[],runtime_known:true,presence_seconds:45,server_time:stamp}}));
  await page.route('**/api/v1/calls',route=>route.fulfill({json:[{id:'local-ended-call',incident_id:identity,kind:'alarm',state:'ended',created_at:stamp}]}));
  await page.route('**/api/v1/incidents**',async route=>{
   const path=new URL(route.request().url()).pathname;
   if(route.request().method()==='POST' && path.endsWith('/status')){
    const body=route.request().postDataJSON();expect(body.status).toBe(action);
    detail.status=action==='rescued'?'closed':'false_alarm';detail.resolution=body.reason;
    detail.history.push({id:'explicit-action',created_at:stamp,action,author:'pilot-admin',author_name:'Pilot Administration',text:body.reason});
    await route.fulfill({json:detail});
   }else await route.fulfill({json:path.endsWith('/incidents') ? (detail.status==='assigned'?[detail]:[]) : detail});
  });
  await page.goto('/');
  await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);
  await page.getByRole('button',{name:'Entwicklungsumgebung öffnen',exact:true}).click();
  await page.getByText(detail.title,{exact:true}).click();
  const drawer=page.locator('.detail-drawer');
  await drawer.getByRole('button',{name:label,exact:true}).click();
  const dialog=page.getByRole('dialog',{name:label,exact:true});
  await dialog.getByLabel('Begründung / Befreiungsbestätigung').fill('Eindeutiger Testabschluss');
  await dialog.getByRole('button',{name:'Bestätigen',exact:true}).click();
  await expect(page.getByRole('button',{name:'Vorgang schließen',exact:true})).not.toBeVisible();
  await page.getByRole('button',{name:/^Vorgang öffnen:/}).click();
  await expect(drawer.locator('.note')).toContainText(label);
  await expect(drawer.locator('.note')).toContainText('Pilot Administration');
  await expect(drawer.locator('.note')).toContainText('Eindeutiger Testabschluss');
  await expect(drawer.getByRole('button',{name:'Abschließen',exact:true})).toHaveCount(0);
  await page.screenshot({path:`webzentrale/reports/call-workflow/${action}-history.png`});
 });
}
