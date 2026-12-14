// Live HTTPS smoke test with an explicitly provisioned disposable account.
// Credentials, OTP material and tokens remain in the private configuration directory.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { createHmac } from 'node:crypto';
import { dirname, join } from 'node:path';
const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const { chromium, expect } = require('@playwright/test');
const file = process.argv[2];
const config = JSON.parse(readFileSync(file, 'utf8'));
// Optional diagnostic override, leaving the server profile unchanged.
const directory = dirname(file);
function otp(secret) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bits = '';
  for (const char of secret.replace(/=/g, '').toUpperCase())
    bits += alphabet.indexOf(char).toString(2).padStart(5, '0');
  const bytes = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) bytes.push(parseInt(bits.slice(i, i + 8), 2));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
  const digest = createHmac('sha1', Buffer.from(bytes)).update(counter).digest();
  return String((digest.readUInt32BE(digest.at(-1) & 15) & 0x7fffffff) % 1000000).padStart(6, '0');
}
const browser = await chromium.launch({args:['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']});
const result = {success:false, base:config.url, checked_at:new Date().toISOString()};
const page = await browser.newPage({viewport:{width:1440,height:1000}});
const errors = [];
page.on('pageerror', e => errors.push(e.message));
try {
  await page.goto(config.url);
  await page.getByRole('button', {name:'Sicher anmelden'}).click();
  await page.locator('#username').fill(config.test_username);
  await page.locator('#password').fill(config.test_password);
  await page.locator('#kc-login').click();
  const otpField = page.locator('#totp, #otp');
  await otpField.waitFor({timeout:30000});
  const setup = await page.locator('#kc-totp-settings').count();
  if (setup) {
    const manual = page.locator('a').filter({hasText:/Unable to scan|Nicht scannen|manuell/i});
    if (await manual.count()) await manual.first().click();
    config.test_totp = (await page.locator('#kc-totp-secret-key').innerText()).replace(/\s/g,'');
    writeFileSync(file,JSON.stringify(config,null,2));
    if (await page.locator('#userLabel').count()) await page.locator('#userLabel').fill('Deployment test');
  }
  await otpField.fill(otp(config.test_totp));
  await page.locator('input[type=submit],button[type=submit]').last().click();
  await expect(page.getByRole('heading',{name:'Deine Zentrale im Überblick'})).toBeVisible({timeout:30000});
  result.mfa_pkce_login = true;
  const token = await page.evaluate(()=>sessionStorage.getItem('elena-token'));
  writeFileSync(join(directory,'deployment-token.json'),JSON.stringify({access_token:token}));
  for (const [nav, heading] of [
    ['Anlagenpark','Anlagenpark'],['Service & Diagnose','Service & Diagnose'],
    ['Nutzung & Auslastung','Nutzung & Auslastung'],['Vertrieb & Potenziale','Vertrieb & Potenziale'],
    ['Administration','Administration']]) {
    await page.getByRole('button',{name:nav,exact:true}).click();
    await expect(page.getByRole('heading',{name:heading,exact:true})).toBeVisible();
    if (nav === 'Nutzung & Auslastung') {
      const event = page.waitForEvent('download');
      await page.getByRole('button',{name:'PDF',exact:true}).click();
      await (await event).saveAs(join(directory,'deployment-report.pdf'));
      result.pdf_export = true;
    }
  }
  await page.getByRole('button',{name:'Telefon verbinden',exact:true}).click();
  await expect(page.getByRole('button',{name:'Telefon bereit',exact:true})).toBeVisible({timeout:15000});
  result.browser_sip_registered = true;
  await page.getByRole('button',{name:'Telefon bereit',exact:true}).click();
  const turn = await page.evaluate(async (turnHost) => {
    const token = sessionStorage.getItem('elena-token');
    const response = await fetch('/api/v1/telephony/profile', {headers:{Authorization:'Bearer '+token}});
    const profile = await response.json();
    if (turnHost) for (const server of profile.ice_servers)
      server.urls = server.urls.map(url => url.replace('elena.fleeton.info', turnHost));
    const pc = new RTCPeerConnection({iceServers:profile.ice_servers,iceTransportPolicy:'relay'});
    const errors = [];
    pc.onicecandidateerror = e => errors.push({code:e.errorCode,text:e.errorText});
    try {
      const gathered = new Promise(resolve => {
        const timer = setTimeout(()=>resolve(false),15000);
        pc.onicecandidate = event => {
          if (event.candidate?.type === 'relay') {clearTimeout(timer);resolve(true);}
        };
      });
      pc.createDataChannel('deployment-check');
      await pc.setLocalDescription(await pc.createOffer());
      return {relay:await gathered, errors};
    } finally {pc.close();}
  }, config.test_turn_host || null);
  result.turn_relay_candidate = turn.relay;
  result.turn_errors = turn.errors;
  await page.screenshot({path:join(directory,'deployment-desktop.png'),fullPage:true});
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:join(directory,'deployment-mobile.png'),fullPage:true});
  result.javascript_errors = errors;
  result.success = errors.length === 0 && result.turn_relay_candidate;
} catch(e) {
  result.error = e.message.replace(/https?:\/\/[^\s]+/g,'[URL]').slice(0,800);
  result.path = new URL(page.url()).pathname;
  await page.screenshot({path:join(directory,'deployment-failure.png'),fullPage:true});
  writeFileSync(join(directory,'deployment-failure.html'),await page.content());
} finally {
  await browser.close();
  writeFileSync(join(directory,'deployment-browser.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify(result));
}
process.exitCode = result.success ? 0 : 1;
