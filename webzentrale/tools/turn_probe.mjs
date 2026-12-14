// Private credential file: {origin, ice_servers:[{urls, username, credential}]}.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const { chromium } = require('@playwright/test');
const config = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const browser = await chromium.launch();
const result = {checked_at:new Date().toISOString(),success:false};
try {
  const page = await browser.newPage();
  await page.goto(config.origin);
  result.probes = [];
  for (const server of config.ice_servers) {
    const probe = await page.evaluate(async (server) => {
      const pc = new RTCPeerConnection({iceServers:[server],iceTransportPolicy:'relay'});
      const errors = [];
      pc.onicecandidateerror = e => errors.push({code:e.errorCode,text:e.errorText});
      try {
        const ready = new Promise(resolve => {
          const timer = setTimeout(()=>resolve(false),15000);
          pc.onicecandidate = event => {
            if (event.candidate?.type === 'relay') {clearTimeout(timer);resolve(true);}
          };
        });
        pc.createDataChannel('turn-check');
        await pc.setLocalDescription(await pc.createOffer());
        return {relay:await ready, errors};
      } finally {pc.close();}
    }, server);
    result.probes.push({url:server.urls,...probe});
  }
  result.success = result.probes.every(probe=>probe.relay);
} finally {
  await browser.close();
  if (process.argv[3]) writeFileSync(process.argv[3],JSON.stringify(result,null,2));
  console.log(JSON.stringify(result));
}
process.exitCode = result.success ? 0 : 1;
