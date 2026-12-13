/* Browser checks of the offline COP installation drawing. © 2026 Jörg Harzmann. */
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),{pathToFileURL}=require('url');
const {chromium}=require('C:/Users/harzmann.EH-SYSTEMHAUS/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..'),out=path.join(root,'output/elena_cop_v02');
(async()=>{
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--allow-file-access-from-files']});
 const results=[];
 try{for(const variant of(process.argv.slice(2).length?process.argv.slice(2):['E','XE'])){
  const errors=[],network=[],page=await browser.newPage({viewport:{width:1600,height:1100}});
  page.on('pageerror',e=>{errors.push(String(e));console.error(e.stack);});page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
  const url=pathToFileURL(path.join(out,`ELENA_COP_${variant}_Interaktiv.html`));
  const imageDir=path.join(out,'Bilder',variant,'Einbau');fs.mkdirSync(imageDir,{recursive:true});
  await page.goto(url.href);await page.waitForFunction(()=>window.VIEWER_READY&&window.viewer.installation);
  const moduleBounds=await page.evaluate(()=>viewer.installation.moduleBounds());assert.ok(moduleBounds.withinEnvelope,JSON.stringify(moduleBounds));assert.deepEqual(moduleBounds.size,[65,130,23.6]);
  assert.equal(await page.evaluate(()=>scene.getObjectByName('ELENA installation target V02').children.find(g=>g.userData.id==='COP').visible),false,'Tableau belongs to installation context, not module explosion');
  const moduleAnchors=await page.evaluate(()=>viewer.installation.assemblyAnchors());
  await page.locator('#exploded').click();assert.equal(await page.evaluate(()=>viewer.state.explode),100);
  await page.screenshot({path:path.join(imageDir,'Explosion_V02.png')});
  await page.locator('#assembled').click();assert.equal(await page.evaluate(()=>viewer.state.explode),0);
  assert.deepEqual(await page.evaluate(()=>viewer.installation.moduleBounds()),moduleBounds);
  await page.locator('#install-envelope').check();await page.locator('[data-cam="left"]').click();
  await page.screenshot({path:path.join(imageDir,'Modul_Bauhoehe_V02.png')});await page.locator('#install-envelope').uncheck();
  await page.locator('[data-cam="iso"]').click();await page.screenshot({path:path.join(imageDir,'Modul_Zusammengebaut_V02.png')});
  await page.locator('#mode-installation').click();assert.equal(await page.locator('#mode-installation').getAttribute('aria-pressed'),'true');
  assert.deepEqual(await page.evaluate(()=>viewer.installation.assemblyAnchors()),moduleAnchors,'Explosion and installation must share the same assembled component positions');
  assert.equal(await page.evaluate(()=>all.visible),false,'Old V01 scene must remain hidden');
  assert.equal(await page.locator('#explosion-controls').isVisible(),false);
  assert.equal(await page.locator('aside').evaluate(el=>el.scrollWidth>el.clientWidth),false,'Desktop controls must fit the sidebar');
  assert.equal(await page.evaluate(()=>viewer.installation.state.mode),'installation');
  assert.ok(page.url().includes('mode=installation'));
  const geometry=await page.evaluate(()=>viewer.installation.geometry());assert.deepEqual(geometry.mountPitch,[57,122]);assert.equal(geometry.hardwareImplemented,true);
  assert.ok(Math.abs(geometry.lightPipeGap-.6)<1e-8);
  assert.equal(geometry.remoteControls.illustrative,true);assert.ok(geometry.remoteControls.alarmConnection.includes('J750'));assert.ok(geometry.remoteControls.lightConnection.includes('J850'));
  assert.ok(geometry.remoteControls.alarm[0]>65,'Alarm is physically separate from SPE module');
  for(let step=1;step<=5;step++){
   await page.locator('#install-step').selectOption(String(step));
   const visible=await page.evaluate(()=>viewer.installation.visible());
   assert.equal(visible.includes('PCB-V02'),step>=3);assert.equal(visible.includes('LICHT'),step>=2);assert.equal(visible.includes('KABEL'),step>=4);assert.equal(visible.includes('DECKEL'),step>=5);
   for(const id of['BEDIENFELD','ETAGEN-TUER','NOTRUF','NOTLICHT'])assert.ok(visible.includes(id));
   assert.equal(visible.includes('NOTRUF-KABEL'),step>=4);assert.equal(visible.includes('NOTLICHT-KABEL'),step>=4);
   if(step===3)await page.locator('#transparent').check();
   await page.screenshot({path:path.join(imageDir,`Schritt_${step}.png`)});
  }
  await page.locator('#install-prev').click();assert.equal(await page.evaluate(()=>viewer.installation.state.step),4);
  await page.locator('#install-next').click();assert.equal(await page.evaluate(()=>viewer.installation.state.step),5);
  await page.locator('#install-thickness').fill('1.2');await page.locator('#install-thickness').dispatchEvent('input');
  assert.equal(await page.locator('#install-gap').getAttribute('data-ok'),'false');assert.ok(await page.evaluate(()=>viewer.installation.geometry().lightPipeGap<0));
  await page.locator('#install-thickness').evaluate(el=>{el.value='2.0';el.dispatchEvent(new Event('input',{bubbles:true}));});
  assert.equal(await page.locator('#install-gap').getAttribute('data-ok'),'true');
  await page.locator('#install-leds').uncheck();assert.equal(await page.evaluate(()=>viewer.installation.visible().includes('LICHT')),false);
  assert.equal(await page.evaluate(()=>viewer.installation.visible().includes('LED-PCB')),true);
  await page.locator('#install-leds').check();await page.locator('#install-cut').check();
  await page.locator('#install-side').click();await page.screenshot({path:path.join(imageDir,'Seitenansicht.png')});
  await page.locator('#install-cut').uncheck();await page.locator('#install-front').click();
  await page.locator('#install-panel-transparent').uncheck();await page.screenshot({path:path.join(imageDir,'Tableaufront.png')});
  const ledPoint=await page.evaluate(()=>{const root=scene.getObjectByName('ELENA installation target V02'),part=root.children.find(g=>g.userData.id==='LICHT').children[0];root.updateMatrixWorld(true);const p=new THREE.Box3().setFromObject(part).getCenter(new THREE.Vector3()).project(camera),r=canvas.getBoundingClientRect();return{x:r.left+(p.x+1)*r.width/2,y:r.top+(1-p.y)*r.height/2};});
  await page.mouse.click(ledPoint.x,ledPoint.y);assert.ok((await page.locator('#part').textContent()).startsWith('LICHT ·'));
  await page.screenshot({path:path.join(imageDir,'Gesamteinbau_Vorn.png')});
  await page.locator('#install-controls').click();assert.equal(await page.evaluate(()=>viewer.installation.state.focus),'controls');
  await page.locator('#install-front').click();await page.screenshot({path:path.join(imageDir,'Bedienfeld_Vorn.png')});
  for(const id of['NOTRUF','NOTLICHT']){
   const point=await page.evaluate(id=>{const g=scene.getObjectByName('ELENA installation target V02').children.find(g=>g.userData.id===id);const p=new THREE.Box3().setFromObject(g.children[0]).getCenter(new THREE.Vector3()).project(camera),r=canvas.getBoundingClientRect();return{x:r.left+(p.x+1)*r.width/2,y:r.top+(1-p.y)*r.height/2};},id);
   await page.mouse.click(point.x,point.y);assert.ok((await page.locator('#part').textContent()).startsWith(id+' ·'));
  }
  await page.locator('#install-light-on').uncheck();assert.equal(await page.evaluate(()=>viewer.installation.state.notlichtOn),false);
  await page.screenshot({path:path.join(imageDir,'Bedienfeld_Notlicht_Aus.png')});await page.locator('#install-light-on').check();
  await page.locator('#install-panel-transparent').check();await page.locator('[data-cam="back"]').click();await page.screenshot({path:path.join(imageDir,'Bedienfeld_Hinten.png')});
  await page.locator('#install-remote').uncheck();assert.equal(await page.evaluate(()=>viewer.installation.state.focus),'all');
  const hidden=await page.evaluate(()=>viewer.installation.visible());for(const id of['BEDIENFELD','ETAGEN-TUER','NOTRUF','NOTLICHT','NOTRUF-KABEL','NOTLICHT-KABEL'])assert.ok(!hidden.includes(id));
  await page.locator('#install-remote').check();await page.locator('#install-module').click();assert.equal(await page.evaluate(()=>viewer.installation.state.focus),'module');
  await page.locator('#install-overview').click();assert.equal(await page.evaluate(()=>viewer.installation.state.focus),'all');
  await page.locator('#install-panel-transparent').check();await page.locator('#install-step').selectOption('3');await page.locator('[data-cam="iso"]').click();
  await page.screenshot({path:path.join(imageDir,'Einbau_Interaktiv.png')});
  await page.locator('#install-dimensions').uncheck();assert.equal(await page.evaluate(()=>viewer.installation.state.dimensions),false);
  await page.locator('#install-dimensions').check();
  // Keyboard adjustment and direct installation link survive a reload.
  await page.locator('#install-thickness').focus();await page.keyboard.press('ArrowRight');
  assert.ok(Math.abs(await page.evaluate(()=>viewer.installation.state.panelThickness)-2.1)<1e-8);
  await page.reload();await page.waitForFunction(()=>window.viewer&&window.viewer.installation);
  assert.equal(await page.evaluate(()=>viewer.installation.state.mode),'installation');
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  await page.locator('#install-step').selectOption('3');await page.screenshot({path:path.join(imageDir,'Einbau_Mobil.png')});
  await page.locator('#mode-explosion').click();assert.equal(await page.evaluate(()=>viewer.installation.state.mode),'explosion');
  await page.locator('#assembled').click();assert.equal(await page.evaluate(()=>viewer.state.explode),0);
  assert.equal(errors.length,0,errors.join('\n'));assert.equal(network.length,0,'Offline viewer performed network requests');
  assert.deepEqual(await page.evaluate(()=>viewer.installation.assemblyAnchors()),moduleAnchors);
  results.push({variant,offline:true,networkRequests:network.length,jsErrors:errors,modeSwitch:true,fiveSteps:true,transparentPanel:true,section:true,dimensions:true,componentSelection:true,remoteAlarmAndLight:true,remoteContactAndSupplyLeads:true,remoteComponentSelection:true,focusViews:true,notlichtSimulation:true,sharedAssemblyModel:true,moduleBounds,optionalLightPipesWithPopulatedLEDs:true,liveGapWarning:true,keyboard:true,directLink:true,mobileNoOverflow:true,explosionRegression:true,geometry});
  console.log(variant,'installation and explosion checks passed');await page.close();
 }}finally{await browser.close();}
 fs.writeFileSync(path.join(out,'Einbau_Viewer_Pruefung.json'),JSON.stringify({date:'2026-12-13',scope:'Interactive geometric design only; not a PCB release or sample verification',results},null,2)+'\n');
 fs.writeFileSync(path.join(out,'Bauhoehen_Pruefung_V02.json'),JSON.stringify({date:'2026-12-13',reference:'Kunden-Kurzhandbuch 2N Lift1 COP: Technische Parameter, Abmessungen 65 x 130 x 24 mm',scope:'Assembled module target geometry; no prototype measurement; external controls, light pipes and leads excluded',results:results.map(r=>({variant:r.variant,sharedAssemblyModel:r.sharedAssemblyModel,...r.moduleBounds}))},null,2)+'\n');
})().catch(e=>{console.error(e);process.exit(1);});
