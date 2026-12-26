// Copyright (c) 2026 Jörg Harzmann. Central inventory search and lifecycle actions operate on isolated local fixtures.
import {test,expect,type Page} from '@playwright/test';

async function request(page:Page,path:string,method='GET',body?:unknown){
 return page.evaluate(async({path,method,body})=>{
  const response=await fetch('/api/v1'+path,{method,headers:{Authorization:'Bearer '+sessionStorage.getItem('elena-token'),'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
  if(!response.ok)throw new Error('Fixture request failed: '+response.status);
  return response.json();
 },{path,method,body});
}
async function select(page:Page,label:string,option:string){
 await page.getByRole('combobox',{name:label,exact:true}).click();
 await page.getByRole('option',{name:option,exact:true}).click();
}

test('Central inventory combines filters and edits, archives and restores directly in DE/EN',async({page})=>{
 test.setTimeout(90000);
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.goto('/');
 await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD!);
 await page.getByRole('button',{name:'Entwicklungsumgebung öffnen'}).click();
 await page.getByRole('button',{name:'Anlagenpark',exact:true}).click();
 const original=(await request(page,'/devices')).find((device:any)=>device.name==='Pico fixture');
 expect(original).toBeTruthy();expect(original.archived_at).toBeNull();
 const token=await page.evaluate(()=>sessionStorage.getItem('elena-token')),origin=new URL(page.url()).origin;
 const name='Inventory Pico '+Date.now();
 try{
 await request(page,'/devices/'+original.id,'PATCH',{revision:original.revision,asset_id:original.asset_id,name:original.name,manufacturer:'Inventory Maker',model:'Inventory Pro',serial_number:'INV-123-456'});
 await page.getByRole('button',{name:'Daten aktualisieren',exact:true}).click();
 // An unrelated global asset search must not hide devices on the new page.
 await page.getByPlaceholder('Anlage oder Standort suchen …').fill('NO SUCH GLOBAL ASSET');
 await page.getByRole('button',{name:'Geräteübersicht',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Geräteübersicht',exact:true})).toBeVisible();
 await expect(page.getByRole('combobox',{name:'Zeitraum',exact:true})).toHaveCount(0);
 await select(page,'Kunde','E2E Sales · Local test');
 await select(page,'Anlage','Pico fixture');
 await page.getByLabel('Geräte suchen',{exact:true}).fill('PICO inv-123');
 await page.getByLabel('Seriennummer',{exact:true}).fill('123');
 await select(page,'Modell','Inventory Pro');
 await select(page,'Datenschnittstelle','Nicht gemeldet');
 await select(page,'Archivstatus','Nicht archivierte Geräte');
 await page.getByRole('button',{name:'Weitere Filter',exact:true}).click();
 await select(page,'Hersteller','Inventory Maker');
 await select(page,'Gerätetyp','Pico');
 await select(page,'Telefonieprotokoll','Ohne konfigurierte Telefonie');
 await select(page,'Telemetriestatus','Keine aktuellen Daten');
 await select(page,'Kontrollrufstatus','Überwachung ausgeschaltet');
 await select(page,'Gerätezugang','Aktiviert');
 const list=page.locator('.device-inventory'),row=list.locator('.inventory-device');
 await expect(row).toHaveCount(1);
 await expect(list.getByRole('status')).toContainText('1 von');
 await expect(row).toContainText('Datenschnittstelle: Nicht gemeldet');
 await page.getByLabel('Seriennummer',{exact:true}).fill('NOT-FOUND');
 await expect(row).toHaveCount(0);
 await expect(page.getByText('Keine Geräte für diese Suche und Filter gefunden.',{exact:true})).toBeVisible();
 await page.getByLabel('Seriennummer',{exact:true}).fill('123');
 await row.getByRole('button',{name:'Gerät bearbeiten',exact:true}).click();
 let dialog=page.getByRole('dialog',{name:'Gerät bearbeiten',exact:true});
 await expect(dialog.getByLabel('Modell',{exact:true})).toHaveValue('Inventory Pro');
 await dialog.getByRole('textbox',{name:'Gerätename',exact:true}).fill(name);
 await dialog.getByRole('button',{name:'Speichern',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(row.getByRole('heading',{name,exact:true})).toBeVisible();
 await row.getByRole('button',{name:'Gerät archivieren',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Gerät archivieren',exact:true});
 await dialog.getByLabel('Begründung').fill('Inventory archive test');
 await dialog.getByRole('button',{name:'Archivieren',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(row).toHaveCount(0);
 await select(page,'Archivstatus','Archivierte Geräte');
 await expect(row.getByText('Gerät archiviert',{exact:true})).toBeVisible();
 await row.getByRole('button',{name:'Gerät wiederherstellen',exact:true}).click();
 dialog=page.getByRole('dialog',{name:'Gerät wiederherstellen',exact:true});
 await dialog.getByLabel('Begründung').fill('Inventory restore test');
 await dialog.getByRole('button',{name:'Wiederherstellen',exact:true}).click();
 await expect(dialog).not.toBeVisible();
 await expect(row).toHaveCount(0);
 await select(page,'Archivstatus','Alle Geräte');
 await row.getByRole('button',{name:'Anlagenkarte öffnen: Pico fixture',exact:true}).click();
 const drawer=page.locator('.detail-drawer');
 await expect(drawer.getByRole('heading',{name:'Pico fixture',exact:true})).toBeVisible();
 await expect(drawer.locator('.device-card')).toContainText(name);
 await drawer.getByRole('button',{name:'Anlagenkarte schließen'}).click();
 await expect(row).toHaveCount(1);
 await page.getByRole('button',{name:'Weitere Filter (6 aktiv)',exact:true}).click();
 await expect(page.getByRole('combobox',{name:'Hersteller',exact:true})).not.toBeVisible();
 await page.screenshot({path:'webzentrale/reports/device-overview/desktop.png',fullPage:true});
 await select(page,'Sprache','English');
 await expect(page.getByRole('heading',{name:'Device overview',exact:true})).toBeVisible();
 await expect(row.getByRole('button',{name:'Edit device',exact:true})).toBeVisible();
 await page.setViewportSize({width:390,height:844});
 await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
 await page.screenshot({path:'webzentrale/reports/device-overview/mobile.png',fullPage:true});
 const current=await request(page,'/devices/'+original.id);
 for(const key of ['asset_id','kind','p100_id','sip_endpoint','enabled','check_calls_enabled','check_due_at','analytics_primary'])expect(current[key]).toEqual(original[key]);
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
