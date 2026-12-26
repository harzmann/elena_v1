// Copyright (c) 2026 Jörg Harzmann. Navigation keeps pending, open and completed emergencies discoverable.
import {test,expect} from '@playwright/test';
test('emergency menu exposes queue, open and completed cases with distinct voice states',async({page})=>{
 const stamp=new Date().toISOString();
 const pending={id:'pending',title:'Wartender Testnotruf',category:'alarm',status:'new',created_at:stamp,notes:[],history:[],calls:[]};
 const open={...pending,id:'open',title:'Offener Testvorgang',assigned_to:'pilot-admin',status:'assigned'};
 const closed={...pending,id:'closed',title:'Abgeschlossener Testvorgang',status:'false_alarm',resolution:'Technischer Funktionstest'};
 await page.route('**/api/v1/operators/workspace',route=>route.fulfill({json:{operators:[],queue:[],sessions:[],runtime_known:true,presence_seconds:45,server_time:stamp}}));
 await page.route('**/api/v1/calls',route=>route.fulfill({json:[{id:'pending-call',incident_id:'pending',state:'waiting',kind:'alarm',created_at:stamp}]}));
 await page.route('**/api/v1/incidents**',route=>{
  const url=new URL(route.request().url());
  const rows=url.searchParams.get('closed_only')==='true'?[closed]:url.searchParams.get('queue_only')==='true'?[pending]:[pending,open];
  return route.fulfill({json:url.pathname.endsWith('/incidents')?rows:url.pathname.endsWith('/closed')?closed:open});
 });
 await page.goto('/');await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);await page.getByRole('button',{name:'Entwicklungsumgebung öffnen',exact:true}).click();
 await page.getByRole('button',{name:'Vorgänge',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Vorgänge',exact:true})).toBeVisible();
 await expect(page.getByRole('article',{name:pending.title,exact:true})).toContainText('Sprachverbindung wartet');
 await page.getByRole('tab',{name:'Offene Vorgänge',exact:true}).click();
 await expect(page.getByRole('article',{name:open.title,exact:true})).toContainText('Kein aktives Gespräch');
 await page.getByRole('tab',{name:'Abgeschlossene Vorgänge',exact:true}).click();
 const row=page.getByRole('article',{name:closed.title,exact:true});await expect(row).toContainText('Vorgang: Fehlalarm');
 await expect(row).toContainText('Technischer Funktionstest');await row.getByRole('button',{name:'Vorgang öffnen',exact:true}).click();
 await expect(page.locator('.detail-drawer')).toContainText(closed.title);
});
