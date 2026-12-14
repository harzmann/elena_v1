import { test, expect } from "@playwright/test";

test("Pilot: Anmeldung, Fachbereiche, Registrierung und mobile Ansicht", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await page
    .getByLabel("Lokales Entwicklungspasswort")
    .fill(process.env.ELENA_E2E_PASSWORD || "local-pilot-browser-test");
  await page
    .getByRole("button", { name: "Entwicklungsumgebung öffnen" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Deine Zentrale im Überblick" }),
  ).toBeVisible();
  await expect(
    page.getByText("Bürohaus Alster · Aufzug 1").first(),
  ).toBeVisible();
  await page.screenshot({
    path: "test-results/01-leitstand.png",
    fullPage: true,
  });
  for (const [nav, heading] of [
    ["Anlagenpark", "Anlagenpark"],
    ["Service & Diagnose", "Service & Diagnose"],
    ["Nutzung & Auslastung", "Nutzung & Auslastung"],
    ["Vertrieb & Potenziale", "Vertrieb & Potenziale"],
    ["Administration", "Administration"],
  ]) {
    await page.getByRole("button", { name: nav, exact: true }).click();
    await expect(
      page.getByRole("heading", { name: heading, exact: true }),
    ).toBeVisible();
    if (nav === "Nutzung & Auslastung") {
      await expect(
        page.getByText("Lastwerte sind Prozentwerte", { exact: false }),
      ).toBeVisible();
      const event = page.waitForEvent("download");
      await page.getByRole("button", { name: "PDF", exact: true }).click();
      const download = await event;
      await download.saveAs("test-results/bericht.pdf");
      await page.screenshot({
        path: "test-results/02-auswertung.png",
        fullPage: true,
      });
    }
  }
  await page.getByRole("button", { name: "Kunden", exact: true }).click();
  await page
    .getByRole("button", { name: "Kunde hinzufügen", exact: true })
    .click();
  const dialog = page.getByRole("dialog");
  const name = "Browserprüfung " + Date.now();
  await dialog.getByLabel("Name", { exact: true }).fill(name);
  await dialog
    .getByLabel("Kontakt", { exact: true })
    .fill("Automatisierter Pilot-Test");
  await dialog.getByRole("button", { name: "Anlegen", exact: true }).click();
  await expect(page.getByRole("heading", { name, exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Anlagenpark", exact: true }).click();
  await page
    .getByRole("button", { name: "Anlage hinzufügen", exact: true })
    .click();
  await dialog.getByLabel("Name", { exact: true }).fill(name + " Aufzug");
  await dialog.getByLabel("Kunde", { exact: true }).click();
  await page.getByRole("option", { name, exact: true }).click();
  await dialog.getByLabel("Adresse", { exact: true }).fill("Teststraße 25");
  await dialog.getByRole("button", { name: "Anlegen", exact: true }).click();
  await expect(page.getByText(name + " Aufzug", { exact: true })).toBeVisible();
  await page
    .getByRole("button", { name: "Gerät registrieren", exact: true })
    .click();
  await dialog.getByLabel("Name", { exact: true }).fill(name + " Pico");
  await dialog.getByLabel("Anlage", { exact: true }).click();
  await page
    .getByRole("option", { name: name + " Aufzug", exact: true })
    .click();
  await dialog.getByLabel("Gerätetyp", { exact: true }).click();
  await page
    .getByRole("option", { name: "Pico-Simulator", exact: true })
    .click();
  await dialog.getByRole("button", { name: "Anlegen", exact: true }).click();
  await expect(dialog.getByText("Gerätezugang einmalig sichern")).toBeVisible();
  await dialog.getByRole("button", { name: "Schließen", exact: true }).click();
  await page.getByText(name + " Aufzug", { exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Geräte & Diagnose" }),
  ).toBeVisible();
  await expect(page.getByText(name + " Pico", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Anlagenkarte schließen" }).click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Menü öffnen" }).click();
  await page
    .getByRole("button", { name: "Leitstand", exact: true })
    .last()
    .click();
  await expect(
    page.getByRole("heading", { name: "Deine Zentrale im Überblick" }),
  ).toBeVisible();
  await page.screenshot({ path: "test-results/03-mobil.png", fullPage: true });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  expect(errors).toEqual([]);
});
