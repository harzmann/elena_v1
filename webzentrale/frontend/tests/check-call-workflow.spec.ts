// Copyright (c) 2026 Jörg Harzmann. Technical check-call review and a unified case list with check-call receipts.
import {test,expect} from '@playwright/test';

test('check-call review uses technical actions and explains continuing deadline monitoring',async({page})=>{
 const stamp=new Date().toISOString();
 const detail:any={id:'check-review',category:'check_overdue',title:'Kontrollrufprüfung E2E',status:'assigned',assigned_to:'pilot-admin',created_at:stamp,notes:[],calls:[],history:[]};
 await page.route('**/api/v1/operators/workspace',r=>r.fulfill({json:{operators:[],queue:[],sessions:[],runtime_known:true,presence_seconds:45,server_time:stamp}}));
 await page.route('**/api/v1/incidents**',async r=>{
  const u=new URL(r.request().url());
  if(r.request().method()==='POST'){
   const body=r.request().postDataJSON();expect(['intervention','closed']).toContain(body.status);detail.status=body.status;detail.resolution=body.reason;
   detail.history.push({id:'step-'+detail.status,action:detail.status,created_at:stamp,author:'pilot-admin',author_name:'Pilot Administration',text:body.reason||''});
   await r.fulfill({json:detail});
  }else await r.fulfill({json:u.pathname.endsWith('/incidents')?(u.searchParams.get('closed_only')==='true'||detail.status!=='closed'?[detail]:[]):detail});
 });
 await page.goto('/');await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);await page.getByRole('button',{name:'Entwicklungsumgebung öffnen',exact:true}).click();
 await page.getByText(detail.title,{exact:true}).click();const drawer=page.locator('.detail-drawer');
 await expect(drawer.getByRole('button',{name:'Befreiung bestätigt',exact:true})).toHaveCount(0);await expect(drawer.getByRole('button',{name:'Fehlalarm',exact:true})).toHaveCount(0);
 await drawer.getByRole('button',{name:'Prüfung starten',exact:true}).click();await expect(drawer.getByRole('button',{name:'Prüfung starten',exact:true})).toHaveCount(0);
 await drawer.getByRole('button',{name:'Kontrollrufprüfung abschließen',exact:true}).click();const dialog=page.getByRole('dialog',{name:'Kontrollrufprüfung abschließen',exact:true});
 await expect(dialog).toContainText('Die Fristüberwachung bleibt aktiv');await expect(dialog.getByRole('button',{name:'Bestätigen',exact:true})).toBeDisabled();
 await dialog.getByLabel('Begründung / durchgeführte Maßnahmen').fill('Kontrollrufprüfung mit dokumentierten Maßnahmen');await dialog.getByRole('button',{name:'Bestätigen',exact:true}).click();
 await expect(page.getByRole('button',{name:'Vorgang schließen',exact:true})).not.toBeVisible();
 await page.getByRole('button',{name:'Vorgänge',exact:true}).click();await page.getByRole('tab',{name:'Abgeschlossene Vorgänge',exact:true}).click();await page.getByRole('button',{name:'Vorgang öffnen',exact:true}).click();
 await expect(drawer.locator('.note')).toContainText(['Prüfung gestartet','Kontrollrufprüfung abgeschlossen']);await expect(drawer).toContainText('Kontrollrufprüfung mit dokumentierten Maßnahmen');
});

test('case types include overdue check calls and valid check calls have a separate log',async({page})=>{
 const stamp=new Date().toISOString();const cases=[{id:'emergency',category:'alarm',title:'Notruf E2E'},{id:'overdue',category:'check_overdue',title:'Überfälliger Kontrollruf E2E'},{id:'fault',category:'fault',title:'Technische Meldung E2E'}].map(x=>({...x,status:'new',created_at:stamp}));
 await page.route('**/api/v1/operators/workspace',r=>r.fulfill({json:{operators:[],queue:[],sessions:[],runtime_known:true,presence_seconds:45,server_time:stamp}}));
 await page.route('**/api/v1/incidents**',r=>{const u=new URL(r.request().url());expect(u.searchParams.get('emergency_only')).not.toBe('true');return r.fulfill({json:u.searchParams.has('category')?cases.filter(x=>x.category===u.searchParams.get('category')):cases});});
 await page.route('**/api/v1/calls?kind=check**',r=>r.fulfill({json:[{id:'valid-check',kind:'check',state:'ended',created_at:stamp}]}));
 await page.goto('/');await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);await page.getByRole('button',{name:'Entwicklungsumgebung öffnen',exact:true}).click();await page.getByRole('button',{name:'Vorgänge',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Vorgänge',exact:true})).toBeVisible();await expect(page.getByRole('article')).toHaveCount(3);
 await page.getByLabel('Vorgangsart',{exact:true}).click();await page.getByRole('option',{name:'Kontrollruf überfällig',exact:true}).click();await expect(page.getByRole('article')).toHaveCount(1);await expect(page.getByRole('article')).toContainText('Überfälliger Kontrollruf E2E');
 await page.getByRole('tab',{name:'Kontrollrufprotokoll',exact:true}).click();await expect(page.getByRole('article')).toContainText('Gültiger Kontrollruf empfangen');
});
