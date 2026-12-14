import {test,expect} from "@playwright/test";
import {readFile} from "node:fs/promises";
test("Internet-Gerätezugang und Servicerufnummern",async({page})=>{
 const errors:string[]=[];page.on("pageerror",e=>errors.push(e.message));
 await page.goto("/");await page.getByLabel("Lokales Entwicklungspasswort").fill(process.env.ELENA_E2E_PASSWORD||"local-pilot-browser-test");await page.getByRole("button",{name:"Entwicklungsumgebung öffnen"}).click();
 await expect(page.getByRole("heading",{name:"Deine Zentrale im Überblick"})).toBeVisible();
 await page.getByRole("button",{name:"Administration",exact:true}).click();
 await expect(page.getByRole("heading",{name:"Servicerufnummern",exact:true})).toBeVisible();
 await page.getByLabel("Bezeichnung",{exact:true}).fill("Service Browserprüfung");await page.getByLabel("Eingehende Servicerufnummer").fill("+49301234567");
 await page.getByLabel("Operatoren in Rufreihenfolge").click();await page.getByRole("option",{name:/operator01/}).click();await page.keyboard.press("Escape");await page.getByRole("button",{name:"Zuordnung speichern"}).click();
 await expect(page.getByRole("button",{name:/Service Browserprüfung · \+49301234567/})).toBeVisible();
 await page.screenshot({path:"test-results/04-servicerufnummern.png",fullPage:true});
 await page.getByRole("button",{name:"Anlagenpark",exact:true}).click();await page.getByRole("button",{name:"Gerät registrieren",exact:true}).click();
 const dialog=page.getByRole("dialog");await dialog.getByLabel("Name",{exact:true}).fill("Internet-Zentrale Browserprüfung");await dialog.getByLabel("Anlage",{exact:true}).click();await page.getByRole("option").first().click();
 await dialog.getByLabel("P100-Kennung (8 Ziffern, optional)").fill("91827364");await expect(dialog.getByText("ELENA über Internet",{exact:true})).toBeVisible();
 await dialog.getByRole("button",{name:"Anlegen",exact:true}).click();await expect(dialog.getByText("Gerätezugang einmalig sichern")).toBeVisible();
 const waiting=page.waitForEvent("download");await dialog.getByRole("button",{name:"Gerätezugang lokal speichern"}).click();const download=await waiting;const path=await download.path();const profile=JSON.parse(await readFile(path!,"utf8"));expect(profile.sip_profile).toBe("elena_cloud");expect(profile.p100_id).toBe("91827364");expect(profile.device_token.length).toBeGreaterThanOrEqual(32);
 expect(errors).toEqual([]);
});
