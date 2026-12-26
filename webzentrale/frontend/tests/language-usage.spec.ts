import {test, expect} from "@playwright/test";

test("Language persists and all usage profiles work in the overview and asset card", async ({page}) => {
  await page.route('**/api/v1/operators/workspace', route => route.fulfill({json:{operators:[],queue:[],sessions:[],runtime_known:true,presence_seconds:45,server_time:new Date().toISOString()}}));
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/");
  await page.getByLabel("Lokales Entwicklungspasswort").fill(process.env.ELENA_E2E_PASSWORD!);
  await page.getByRole("button", {name: "Entwicklungsumgebung öffnen"}).click();
  await expect(page.getByRole("heading", {name: "Deine Zentrale im Überblick"})).toBeVisible();
  const widget = page.locator(".usage-widget").first();
  await widget.getByRole("tab", {name:"Woche", exact:true}).click();
  await expect(widget.getByRole("tabpanel")).toHaveAttribute("aria-label", "Fahrten nach Wochentag");
  await expect(widget.locator(".bar-slot")).toHaveCount(7);
  await widget.getByRole("tab", {name:"Monat", exact:true}).click();
  await expect(widget.locator(".bar-slot")).toHaveCount(31);
  await page.getByRole("combobox", {name:"Sprache", exact:true}).click();
  await page.getByRole("option", {name:"English", exact:true}).click();
  await expect(page.getByRole("heading", {name:"Your control centre at a glance"})).toBeVisible();
  await expect(widget.getByRole("tab", {name:"Month",exact:true})).toHaveAttribute("aria-selected","true");
  await page.reload();
  await expect(page.getByRole("heading", {name:"Your control centre at a glance"})).toBeVisible();
  await page.getByRole("button", {name:"Asset portfolio",exact:true}).click();
  await page.getByText("Bürohaus Alster · Aufzug 1", {exact:true}).first().click();
  const drawer = page.locator(".detail-drawer");
  await expect(drawer.getByText("Trips for this asset")).toBeVisible();
  for (const [mode, count] of [["Week",7],["Month",31],["Day",24]] as const) {
    await drawer.getByRole("tab", {name:mode,exact:true}).click();
    await expect(drawer.locator(".bar-slot")).toHaveCount(count);
  }
  await page.setViewportSize({width:390,height:844});
  await drawer.getByRole("tab", {name:"Month",exact:true}).click();
  await expect(drawer.locator(".bar-slot")).toHaveCount(31);
  await drawer.evaluate(element => { element.parentElement!.scrollTop = 0; });
  await page.screenshot({path:"test-results/usage-mobile.png",fullPage:false});
  await drawer.getByRole("button",{name:"Close asset details"}).click();
  await expect(page.getByRole("combobox", {name:"Language",exact:true})).toBeVisible();
  await page.setViewportSize({width:1440,height:1000});
  await page.getByRole("combobox", {name:"Language",exact:true}).click();
  await page.getByRole("option", {name:"Deutsch",exact:true}).click();
  await expect(page.getByRole("heading", {name:"Anlagenpark",exact:true})).toBeVisible();
  expect(errors).toEqual([]);
});
