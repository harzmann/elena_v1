import { createRequire } from 'node:module';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
const require=createRequire(new URL('../frontend/package.json',import.meta.url));
const {chromium,expect}=require('@playwright/test');
const base=process.argv[2]||'https://elena.fleeton.info';
const folder=fileURLToPath(new URL('../reports/branding/',import.meta.url));mkdirSync(folder,{recursive:true});
const prefix=new URL(base).hostname==='127.0.0.1'?'local':'public';
const browser=await chromium.launch();
const result={base,success:false};
try{
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(base);
 await expect(page.locator('.login-logo-panel img')).toBeVisible();
 await expect.poll(()=>page.locator('.login-logo-panel img').evaluate(e=>e.naturalWidth)).toBeGreaterThan(0);
 await page.screenshot({path:resolve(folder,prefix+'-login-desktop.png'),fullPage:true});
 result.desktop_logo=true;
 await page.setViewportSize({width:390,height:844});
 await expect(page.locator('.login-mobile-logo')).toBeVisible();
 await page.screenshot({path:resolve(folder,prefix+'-login-mobile.png'),fullPage:true});result.mobile_logo=true;
 if(process.argv[3]){
  const env=Object.fromEntries(readFileSync(process.argv[3],'utf8').replace(/^\uFEFF/,'').split(/\r?\n/).filter(l=>l.includes('=')).map(l=>[l.slice(0,l.indexOf('=')),l.slice(l.indexOf('=')+1)]));
  await page.setViewportSize({width:1440,height:1000});
  await page.getByLabel('Lokales Entwicklungspasswort').fill(env.ELENA_DEV_PASSWORD);
  await page.getByRole('button',{name:'Entwicklungsumgebung öffnen'}).click();
  await expect(page.getByRole('heading',{name:'Deine Zentrale im Überblick'})).toBeVisible();
  await expect(page.locator('.sidebar-logo-panel img').first()).toBeVisible();
  await page.screenshot({path:resolve(folder,prefix+'-dashboard.png'),fullPage:true});result.authenticated_logo=true;
 }
 result.javascript_errors=errors;result.success=errors.length===0;
}finally{await browser.close();writeFileSync(resolve(folder,prefix+'-result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));}
process.exitCode=result.success?0:1;
