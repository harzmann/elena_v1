// Copyright (c) 2026 Jörg Harzmann. Device lifecycle, ownership, monitoring, revision conflicts and bilingual mobile UI.
import {test,expect,type Page} from '@playwright/test';

async function request(page:Page,path:string,method='GET',body?:unknown){
 return page.evaluate(async({path,method,body})=>{
  const response=await fetch('/api/v1'+path,{method,headers:{Authorization:'Bearer '+sessionStorage.getItem('elena-token'),'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
  if(!response.ok)throw new Error('Fixture request failed: '+response.status);
  return response.json();
 },{path,method,body});
}

test('Device metadata, conflict, archive filter, operational visibility, restore and English mobile view',async({page})=>{
 test.setTimeout(90000);
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.goto('/');
 await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);
 await page.getByRole('button',{name:'Entwicklungsumgebung öffnen'}).click();
 await page.getByRole('button',{name:'Anlagenpark',exact:true}).click();
 const original=(await request(page,'/devices')).find((device:any)=>device.name==='Pico fixture');
 expect(original).toBeTruthy();
 const token=await page.evaluate(()=>sessionStorage.getItem('elena-token'));
 const origin=new URL(page.url()).origin;
 const name='E2E device '+Date.now();
 try{
 await page.getByText('Pico fixture',{exact:true}).click();
 const drawer=page.locator('.detail-drawer'),card=drawer.locator('.device-card').first();
 await expect(card).toContainText('Kontrollrufüberwachung deaktiviert');
 await card.getByRole('button',{name:'Gerät bearbeiten',exact:true}).click();
 let dialog=page.getByRole('dialog',{name:'Gerät bearbeiten',exact:true});
 await expect(dialog.getByRole('textbox',{name:'Gerätename',exact:true})).toHaveValue('Pico fixture');
 await dialog.getByRole('textbox',{name:'Gerätename',exact:true}).fill(name);
 await dialog.getByLabel('Hersteller',{exact:true}).fill('ELENA Test');
 await dialog.getByLabel('Modell',{exact:true}).fill('Pico 2 W LCD');
 await dialog.getByLabel('Seriennummer',{exact:true}).fill('E2E-Serial');
 await dialog.getByLabel('Einbauort',{exact:true}).fill('Labor');
 await dialog.getByLabel('Hinweise zum Gerät',{exact:true}).fill('Nur Simulation');
 await dialog.getByRole('tab',{name:'Zuordnung & Überwachung',exact:true}).click();
 await expect(dialog.getByText('Pico fixture',{exact:true})).toBeVisible();
 await expect(dialog.getByText('Deaktiviert',{exact:true})).toBeVisible();
 await expect(dialog.getByRole('textbox')).toHaveCount(0);
 await dialog.getByRole('button',{name:'Speichern',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(card.getByText(name,{exact:true})).toBeVisible();
 await expect(card.getByText('Nur Simulation',{exact:true})).toBeVisible();
 await card.getByRole('button',{name:'Gerät bearbeiten',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Gerät bearbeiten',exact:true});
 await expect(dialog.getByLabel('Seriennummer',{exact:true})).toHaveValue('E2E-Serial');
 await dialog.getByLabel('Hinweise zum Gerät',{exact:true}).fill('UNSAVED LOCAL NOTE');
 const fresh=await request(page,'/devices/'+original.id);
 await request(page,'/devices/'+original.id,'PATCH',{revision:fresh.revision,asset_id:original.asset_id,name,manufacturer:'Parallel manufacturer'});
 await dialog.getByRole('button',{name:'Speichern',exact:true}).click();
 await expect(dialog.getByText('Gerät wurde zwischenzeitlich geändert; aktuellen Stand laden',{exact:true})).toBeVisible();
 await expect(dialog.getByLabel('Hinweise zum Gerät',{exact:true})).toHaveValue('UNSAVED LOCAL NOTE');
 await dialog.getByRole('button',{name:'Aktuellen Stand laden',exact:true}).click();
 await expect(dialog.getByLabel('Hersteller',{exact:true})).toHaveValue('Parallel manufacturer');
 await expect(dialog.getByLabel('Hinweise zum Gerät',{exact:true})).toHaveValue('Nur Simulation');
 await dialog.getByRole('button',{name:'Abbrechen',exact:true}).click();
 await card.getByRole('button',{name:'Gerät archivieren',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Gerät archivieren',exact:true});
 await expect(dialog.getByRole('button',{name:'Archivieren',exact:true})).toBeDisabled();
 await dialog.getByLabel('Begründung').fill('E2E device archive');
 await dialog.getByRole('button',{name:'Archivieren',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(card.getByText('Gerät archiviert',{exact:true})).toBeVisible();
 await expect(card).toContainText('Kontrollrufüberwachung deaktiviert');
 await drawer.getByRole('combobox',{name:/Geräteanzeige/}).click();
 await page.getByRole('option',{name:'Nicht archivierte Geräte',exact:true}).click();
 await expect(drawer.locator('.device-card')).toHaveCount(0);
 await expect(drawer.getByText('Der Filter betrifft nur diese Geräteliste. Die Überwachung berücksichtigt weiterhin alle Geräte.',{exact:true})).toBeVisible();
 await drawer.getByRole('combobox',{name:/Geräteanzeige/}).click();
 await page.getByRole('option',{name:'Archivierte Geräte',exact:true}).click();
 await expect(card.getByText(name,{exact:true})).toBeVisible();
 await drawer.getByRole('button',{name:'Anlagenkarte schließen'}).click();
 await page.getByRole('button',{name:'Service & Diagnose',exact:true}).click();
 const service=page.locator('.device-row').filter({hasText:name});
 await expect(service.getByText('Gerät archiviert',{exact:true})).toBeVisible();
 await service.getByRole('button',{name:'Gerät wiederherstellen',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Gerät wiederherstellen',exact:true});
 await dialog.getByLabel('Begründung').fill('E2E device restore');
 await dialog.getByRole('button',{name:'Wiederherstellen',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(service.getByText('Gerät archiviert',{exact:true})).not.toBeVisible();
 await service.getByRole('button',{name:'Gerät bearbeiten',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Gerät bearbeiten',exact:true});
 await dialog.getByRole('tab',{name:'Änderungshistorie',exact:true}).click();
 await expect(dialog.getByText(/Gerät archiviert ·/).first()).toBeVisible();
 await expect(dialog.getByText(/Gerät wiederhergestellt ·/).first()).toBeVisible();
 await dialog.getByRole('button',{name:'Abbrechen',exact:true}).click();
 await page.getByRole('combobox',{name:'Sprache',exact:true}).click();
 await page.getByRole('option',{name:'English',exact:true}).click();
 await service.getByRole('button',{name:'Edit device',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Edit device',exact:true});
 await expect(dialog.getByLabel('Serial number',{exact:true})).toHaveValue('E2E-Serial');
 await page.setViewportSize({width:390,height:844});
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.screenshot({path:'webzentrale/reports/devices/mobile-edit.png',fullPage:true});
 const current=await request(page,'/devices/'+original.id);
 for(const key of ['id','asset_id','kind','p100_id','sip_endpoint','check_calls_enabled','check_due_at','analytics_primary'])expect(current[key]).toEqual(original[key]);
 expect(errors).toEqual([]);
 }finally{
  const cleanup=async(path:string,method='GET',body?:unknown)=>{
   const response=await fetch(origin+'/api/v1'+path,{method,signal:AbortSignal.timeout(10000),headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
   if(!response.ok)throw new Error('Fixture cleanup failed: '+response.status);
   return response.json();
  };
  let latest=await cleanup('/devices/'+original.id);
  if(latest.archived_at)latest=await cleanup('/devices/'+original.id+'/restore','POST',{revision:latest.revision,reason:'E2E cleanup'});
  const keys=['asset_id','name','manufacturer','model','serial_number','installation_location','notes'];
  await cleanup('/devices/'+original.id,'PATCH',{...Object.fromEntries(keys.map(key=>[key,original[key]])),revision:latest.revision});
  await cleanup('/me/preferences','PATCH',{language:'de'});
 }
});
