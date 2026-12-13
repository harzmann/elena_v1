const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require('C:/Users/harzmann.EH-SYSTEMHAUS/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const stage='Z:/Entwicklung/pico_notruf_datenlogger/output/elena_v02';
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--allow-file-access-from-files']});
 const page=await browser.newPage({viewport:{width:2400,height:1500},deviceScaleFactor:1});const errors=[];page.on('pageerror',e=>errors.push(String(e)));
 const defs=[['System_Produktbild','all','iso',0,0,'ELENA · Elevator Network Assistent | CombiNorm Control'],['Zentrale_Produktbild','Z','iso',0,0,'ELENA Zentrale | CNC 210.0'],['IO_Produktbild','I','iso',0,0,'ELENA 8 DI / 8 DO | CNC 210.0'],['LTE_Produktbild','M','iso',0,0,'ELENA 4G LTE / VoLTE | CNC 105.0'],['System_Draufsicht','all','top',0,0,'Draufsicht | getrennte Hutschienenmodule'],['System_Rueckansicht','all','back',0,0,'Rueckansicht | DIN TS35'],['Zentrale_Offen','Z','iso',0,1,'ELENA Zentrale | Blick auf den Bestueckungsentwurf'],['IO_Offen','I','top',0,1,'I/O | Bestueckungsentwurf'],['LTE_Offen','M','iso',0,1,'LTE | Bestueckungsentwurf'],['System_Explosion','all','iso',100,0,'Explosionsansicht | Gesamtsystem'],['Zentrale_Explosion','Z','iso',100,0,'Explosionsansicht | Zentrale'],['IO_Explosion','I','iso',100,0,'Explosionsansicht | I/O'],['LTE_Explosion','M','iso',100,0,'Explosionsansicht | LTE']];
 fs.mkdirSync(path.join(stage,'Bilder'),{recursive:true});
 defs.push(['System_Front','all','front',0,0,'Vorderansicht | Hutschienenmodule'],['System_Links','all','left',0,0,'Seitenansicht links'],['System_Rechts','all','right',0,0,'Seitenansicht rechts']);
 defs.push(['Zentrale_Anschluesse_Detail','Z','ports',0,0,'ELENA Zentrale | USB-C und RJ45'],['Zentrale_Anschluesse_Frontal','Z','ports-front',0,0,'ELENA Zentrale | frontale Anschlussansicht']);
 const todo=process.argv.includes('--ports')?defs.filter(d=>d[0].includes('Anschluesse')):process.argv.includes('--test')?defs.slice(0,1):process.argv.includes('--extras')?defs.filter(d=>d[0].includes('Explosion')||['System_Front','System_Links','System_Rechts'].includes(d[0])):defs;
 for(const [name,model,cam,explode,transparent,title] of todo){
  const u=pathToFileURL(path.join(stage,'ELENA_Explosionszeichnung_Interaktiv.html'));u.search=new URLSearchParams({render:'1',model,cam,explode:String(explode),transparent:String(transparent),title}).toString();
  await page.goto(u.href);await page.waitForFunction(()=>window.VIEWER_READY===true,{timeout:30000});await page.evaluate(()=>window.viewer.render());await page.screenshot({path:path.join(stage,'Bilder',name+'.png')});fs.writeFileSync(path.join(stage,'Bilder',name+'_Anker.json'),JSON.stringify(await page.evaluate(()=>window.viewer.anchors()),null,2));console.log(name,await page.evaluate(()=>window.viewer.state));
 }
 // Exercise real interactive controls (including camera and keyboard slider).
 if(!process.argv.includes('--test')){
  await page.goto(pathToFileURL(path.join(stage,'ELENA_Explosionszeichnung_Interaktiv.html')).href);await page.waitForFunction(()=>window.VIEWER_READY);
  await page.selectOption('#module','I');await page.locator('#exploded').click();if((await page.evaluate(()=>window.viewer.state)).explode!==100)throw Error('Explode control failed');
  await page.locator('#assembled').click();await page.locator('#transparent').check();await page.locator('[data-cam="top"]').click();
  await page.locator('#explode').focus();await page.keyboard.press('ArrowRight');if((await page.evaluate(()=>window.viewer.state)).explode<=0)throw Error('Keyboard slider failed');
  await page.screenshot({path:path.join(stage,'Bilder','Interaktive_Ansicht_UI.png')});
  fs.writeFileSync(path.join(stage,'Viewer_Pruefung.json'),JSON.stringify({browser:'Chromium/Chrome headless',offline:true,explosion:true,transparency:true,camera:true,keyboard_slider:true,js_errors:errors},null,2));
 }
 if(errors.length)throw Error(errors.join('\n'));await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
