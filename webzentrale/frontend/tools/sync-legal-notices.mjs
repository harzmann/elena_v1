// Keep the dialog and downloadable files identical to the repository notices.
// Portable frontend copies use their bundled legal texts when the repo is absent.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

const root = new URL("../../../", import.meta.url);
const publicDirectory = new URL("../public/legal/", import.meta.url);
mkdirSync(publicDirectory, { recursive: true });
const notices = {};
for (const [source, target, key] of [
  ["COPYRIGHT.md", "COPYRIGHT.txt", "copyright"],
  ["LICENSE", "LICENSE.txt", "license"],
  ["THIRD_PARTY_NOTICES.md", "THIRD_PARTY_NOTICES.md", "thirdParty"],
]) {
  const canonical = new URL(source, root);
  const bundled = new URL(target, publicDirectory);
  const text = readFileSync(existsSync(canonical) ? canonical : bundled, "utf8");
  writeFileSync(bundled, text);
  notices[key] = text;
}
writeFileSync(
  new URL("../src/legal-notices.json", import.meta.url),
  JSON.stringify(notices, null, 2) + "\n",
);
console.log("Copyright- und Lizenztexte synchronisiert.");
