import {test, expect} from "@playwright/test";

test("Adding permission preserves an existing user's chosen language", async ({page}) => {
  await page.goto("/");
  await page.getByLabel("Lokales Entwicklungspasswort").fill(process.env.ELENA_E2E_PASSWORD!);
  await page.getByRole("button", {name:"Entwicklungsumgebung öffnen"}).click();
  await expect(page.getByRole("heading", {name:"Deine Zentrale im Überblick"})).toBeVisible();
  const token = await page.evaluate(() => sessionStorage.getItem("elena-token"));
  const headers = {Authorization: `Bearer ${token}`};
  const customers = await (await page.request.get("/api/v1/customers", {headers})).json();
  const subject = "language-browser-" + Date.now();
  const created = await page.request.post("/api/v1/memberships", {headers, data:{subject, role:"customer_reader", customer_id:customers[0].id, language:"en"}});
  expect(created.status()).toBe(201);
  try {
    await page.getByRole("button", {name:"Administration",exact:true}).click();
    await page.getByRole("button", {name:"Berechtigung hinzufügen"}).click();
    const dialog = page.getByRole("dialog");
    await dialog.getByLabel("Keycloak Benutzer-ID (sub)", {exact:true}).fill(subject);
    await expect(dialog.getByRole("combobox", {name:"Voreingestellte Sprache"})).toContainText("English");
    await dialog.getByRole("combobox", {name:"Rolle",exact:true}).click();
    await page.getByRole("option", {name:"Vertrieb",exact:true}).click();
    await dialog.getByRole("button", {name:"Speichern",exact:true}).click();
    await expect(dialog).not.toBeVisible();
    const data = await (await page.request.get("/api/v1/administration", {headers})).json();
    const rows = data.memberships.filter((row:{subject:string}) => row.subject === subject);
    expect(rows).toHaveLength(2);
    expect(rows.every((row:{language:string}) => row.language === "en")).toBeTruthy();
  } finally {
    const data = await (await page.request.get("/api/v1/administration", {headers})).json();
    for (const row of data.memberships.filter((row:{subject:string}) => row.subject === subject))
      await page.request.delete("/api/v1/memberships/" + row.id, {headers});
  }
});
