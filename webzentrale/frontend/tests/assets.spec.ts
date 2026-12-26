// Copyright (c) 2026 Jörg Harzmann. Asset lifecycle UI, conflict handling and preserved operational visibility.
import {test,expect,type Page} from '@playwright/test';

async function request(page:Page,path:string,method='GET',body?:unknown){
 return page.evaluate(async({path,method,body})=>{
  const response=await fetch('/api/v1'+path,{method,headers:{Authorization:'Bearer '+sessionStorage.getItem('elena-token'),'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
  if(!response.ok)throw new Error('Fixture request failed: '+response.status);
  return response.json();
 },{path,method,body});
}
async function login(page:Page){
 await page.goto('/');
 await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);
 await page.getByRole('button',{name:'Entwicklungsumgebung öffnen'}).click();
 await page.getByRole('button',{name:'Anlagenpark',exact:true}).click();
}

test('Asset edit, conflict, archive, operational visibility, restore, history and English mobile view',async({page})=>{
 test.setTimeout(120000);
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await login(page);
 const token=await page.evaluate(()=>sessionStorage.getItem('elena-token'));
 const origin=new URL(page.url()).origin;
 const original=(await request(page,'/assets')).find((a:any)=>a.name==='Pico fixture');
 expect(original).toBeTruthy();
 const devices=(await request(page,'/devices')).filter((d:any)=>d.asset_id===original.id);
 expect(devices.length).toBeGreaterThan(0);
 const updated='E2E asset '+Date.now();
 try{
 await page.getByText('Pico fixture',{exact:true}).click();
 const drawer=page.locator('.detail-drawer');
 await drawer.getByRole('button',{name:'Anlage bearbeiten',exact:true}).click();
 let dialog=page.getByRole('dialog',{name:'Anlage bearbeiten',exact:true});
 await expect(dialog.getByRole('textbox',{name:'Anlagenname',exact:true})).toHaveValue('Pico fixture');
 await dialog.getByRole('textbox',{name:'Anlagenname',exact:true}).fill(updated);
 await dialog.getByLabel('Adresse',{exact:true}).fill('Teststraße 42');
 await dialog.getByLabel('Nennlast (kg)',{exact:true}).fill('800');
 await dialog.getByRole('button',{name:'Haltestelle hinzufügen',exact:true}).click();
 await dialog.getByLabel('Haltestellenkennung',{exact:true}).last().fill('E2E');
 await dialog.getByLabel('Bezeichnung',{exact:true}).last().fill('Testhaltestelle');
 await dialog.getByRole('tab',{name:'Befreiung & Ansprechpartner',exact:true}).click();
 await dialog.getByLabel('Befreiungsanweisung',{exact:true}).fill('Nur Simulation: keine reale Befreiung.');
 await dialog.getByRole('button',{name:'Ansprechpartner hinzufügen',exact:true}).click();
 await dialog.getByLabel('Name des Ansprechpartners',{exact:true}).last().fill('E2E Service');
 await dialog.getByLabel('Telefon',{exact:true}).last().fill('+49 30 123');
 await dialog.getByRole('button',{name:'Speichern',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(drawer.getByRole('heading',{name:updated,exact:true})).toBeVisible();
 await drawer.getByRole('button',{name:'Anlage bearbeiten',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Anlage bearbeiten',exact:true});
 await expect(dialog.getByLabel('Adresse',{exact:true})).toHaveValue('Teststraße 42');
 await expect(dialog.getByLabel('Bezeichnung',{exact:true}).last()).toHaveValue('Testhaltestelle');
 // A second writer changes the revision; the open editor must preserve its draft.
 await dialog.getByLabel('Adresse',{exact:true}).fill('Unsaved local draft');
 const fresh=await request(page,'/assets/'+original.id);
 await request(page,'/assets/'+original.id,'PATCH',{customer_id:original.customer_id,name:updated,revision:fresh.revision,building:'Parallel change'});
 await dialog.getByRole('button',{name:'Speichern',exact:true}).click();
 await expect(dialog.getByText('Anlage wurde zwischenzeitlich geändert; aktuellen Stand laden',{exact:true})).toBeVisible();
 await expect(dialog.getByLabel('Adresse',{exact:true})).toHaveValue('Unsaved local draft');
 await dialog.getByRole('button',{name:'Aktuellen Stand laden',exact:true}).click();
 await expect(dialog.getByLabel('Adresse',{exact:true})).toHaveValue('Teststraße 42');
 await expect(dialog.getByLabel('Gebäude',{exact:true})).toHaveValue('Parallel change');
 await dialog.getByRole('button',{name:'Abbrechen',exact:true}).click();
 await drawer.getByRole('button',{name:'Archivieren',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Anlage archivieren',exact:true});
 await expect(dialog.getByRole('button',{name:'Archivieren',exact:true})).toBeDisabled();
 await dialog.getByLabel('Begründung').fill('E2E archive');
 await dialog.getByRole('button',{name:'Archivieren',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(drawer.getByText('Archiviert',{exact:true})).toBeVisible();
 await expect(drawer.getByText(devices[0].name,{exact:true})).toBeVisible();
 await drawer.getByRole('button',{name:'Anlagenkarte schließen'}).click();
 await expect(page.getByText(updated,{exact:true})).not.toBeVisible();
 await page.getByRole('combobox',{name:/Anlagenstatus/}).click();
 await page.getByRole('option',{name:'Archivierte Anlagen',exact:true}).click();
 await page.getByText(updated,{exact:true}).click();
 await expect(drawer.getByText('E2E archive',{exact:true})).toBeVisible();
 await drawer.getByRole('button',{name:'Anlagenkarte schließen'}).click();
 await page.getByRole('button',{name:'Service & Diagnose',exact:true}).click();
 await expect(page.locator('.device-row').filter({hasText:updated})).toBeVisible();
 await page.locator('.device-row').filter({hasText:updated}).getByRole('button',{name:'Diagnose',exact:true}).click();
 await drawer.getByRole('button',{name:'Wiederherstellen',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Anlage wiederherstellen',exact:true});
 await dialog.getByLabel('Begründung').fill('E2E restore');
 await dialog.getByRole('button',{name:'Wiederherstellen',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(drawer.getByText('Archiviert',{exact:true})).not.toBeVisible();
 await drawer.getByRole('button',{name:'Anlage bearbeiten',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Anlage bearbeiten',exact:true});
 await dialog.getByRole('tab',{name:'Änderungshistorie',exact:true}).click();
 await expect(dialog.getByText(/Anlage archiviert ·/).first()).toBeVisible();
 await expect(dialog.getByText(/Anlage wiederhergestellt ·/).first()).toBeVisible();
 await dialog.getByRole('button',{name:'Abbrechen',exact:true}).click();
 await drawer.getByRole('button',{name:'Anlagenkarte schließen'}).click();
 await page.getByRole('combobox',{name:'Sprache',exact:true}).click();
 await page.getByRole('option',{name:'English',exact:true}).click();
 await page.locator('.device-row').filter({hasText:updated}).getByRole('button',{name:'Diagnostics',exact:true}).click();
 await drawer.getByRole('button',{name:'Edit installation',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Edit installation',exact:true});
 await expect(dialog.getByLabel('Building',{exact:true})).toHaveValue('Parallel change');
 await page.setViewportSize({width:390,height:844});
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.screenshot({path:'webzentrale/reports/assets/mobile-edit.png',fullPage:true});
 const afterDevices=(await request(page,'/devices')).filter((d:any)=>d.asset_id===original.id);
 expect(afterDevices.map((d:any)=>[d.id,d.check_calls_enabled])).toEqual(devices.map((d:any)=>[d.id,d.check_calls_enabled]));
 expect(errors).toEqual([]);
 }finally{
  // Node's request survives a closed test page, so failed UI checks still restore the isolated fixture.
  const cleanup=async(path:string,method='GET',body?:unknown)=>{
   const response=await fetch(origin+'/api/v1'+path,{method,signal:AbortSignal.timeout(10000),headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
   if(!response.ok)throw new Error('Fixture cleanup failed: '+response.status);
   return response.json();
  };
  const current=await cleanup('/assets/'+original.id);
  if(current.archived_at)await cleanup('/assets/'+original.id+'/restore','POST',{revision:current.revision,reason:'E2E cleanup'});
  const latest=await cleanup('/assets/'+original.id);
  const fields=['customer_id','name','building','address','floors','latitude','longitude','contacts','rescue_instructions','commissioned_year','rated_load_kg'];
  await cleanup('/assets/'+original.id,'PATCH',{...Object.fromEntries(fields.map(key=>[key,original[key]])),revision:latest.revision});
  await cleanup('/me/preferences','PATCH',{language:'de'});
 }
});
