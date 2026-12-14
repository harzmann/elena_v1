import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { createHash, createHmac, randomBytes } from "node:crypto";

const config = JSON.parse(readFileSync(process.argv[2], "utf8"));
const verifier = randomBytes(48).toString("base64url");
const challenge = createHash("sha256").update(verifier).digest("base64url");
const redirect = config.base + "/callback";
const params = new URLSearchParams({
  client_id: "elena-web",
  redirect_uri: redirect,
  response_type: "code",
  scope: "openid profile email",
  state: "local-auth-smoke",
  code_challenge: challenge,
  code_challenge_method: "S256",
});
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  try {
    await page.goto(
      config.base + "/auth/realms/elena/protocol/openid-connect/auth?" + params,
    );
    await page.locator("#username").fill("pilot-user");
    await page.locator("#password").fill(config.password);
    await page.locator("#kc-login").click();
    await page.locator("#kc-totp-settings").waitFor({ timeout: 30000 });
    const manual = page
      .locator("a")
      .filter({ hasText: /Unable to scan|Nicht scannen|manuell/i });
    if (await manual.count()) await manual.first().click();
    const secret = (
      await page.locator("#kc-totp-secret-key").innerText()
    ).replace(/\s/g, "");
    const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
    let bits = "";
    for (const char of secret.replace(/=/g, "").toUpperCase())
      bits += alphabet.indexOf(char).toString(2).padStart(5, "0");
    const bytes = [];
    for (let i = 0; i + 8 <= bits.length; i += 8)
      bytes.push(parseInt(bits.slice(i, i + 8), 2));
    const counter = Buffer.alloc(8);
    counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
    const digest = createHmac("sha1", Buffer.from(bytes))
      .update(counter)
      .digest();
    const offset = digest.at(-1) & 15;
    const otp = String(
      (digest.readUInt32BE(offset) & 0x7fffffff) % 1000000,
    ).padStart(6, "0");
    await page.locator("#totp").fill(otp);
    const label = page.locator("#userLabel");
    if (await label.count()) await label.fill("Pilot test");
    await page.locator("input[type=submit],button[type=submit]").last().click();
    await page.waitForURL(
      (url) => url.pathname === "/callback" && url.searchParams.has("code"),
      { timeout: 30000 },
    );
    const callback = new URL(page.url());
    const response = await fetch(
      config.base + "/auth/realms/elena/protocol/openid-connect/token",
      {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({
          grant_type: "authorization_code",
          client_id: "elena-web",
          redirect_uri: redirect,
          code: callback.searchParams.get("code"),
          code_verifier: verifier,
        }),
      },
    );
    if (!response.ok)
      throw new Error("PKCE code exchange failed: " + response.status);
    const tokens = await response.json();
    writeFileSync(
      config.output,
      JSON.stringify({
        mfa_setup_required: true,
        pkce_exchange: true,
        access_token: tokens.access_token,
      }),
    );
  } catch (error) {
    writeFileSync(config.output + ".path", new URL(page.url()).pathname);
    writeFileSync(config.output + ".html", await page.content());
    await page.screenshot({ path: config.output + ".png", fullPage: true });
    throw error;
  }
} finally {
  await browser.close();
}
