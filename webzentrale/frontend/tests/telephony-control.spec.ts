import { test, expect } from "@playwright/test";

// Every runtime request is intercepted. These checks must never control a real PBX.
test("Schalten, Gesprächssperre und unbekannter Status", async ({ page }) => {
  let state = "off", channels: number | null = 0, unavailable = false;
  const commands: boolean[] = [];
  await page.route("**/api/v1/telephony/runtime", async route => {
    if (unavailable) return route.fulfill({ status: 503, json: { detail: "Status unbekannt" } });
    if (route.request().method() === "POST") {
      commands.push(route.request().postDataJSON().enabled);
      state = commands.at(-1) ? "running" : "off";
    }
    await route.fulfill({ json: {
      state, services: { asterisk: state !== "off", turn: state !== "off" },
      active_channels: channels, can_stop: channels === 0,
    } });
  });
  await page.goto("/tests/fixtures/telephony-control.html");
  const control = page.getByRole("switch", { name: "Telefonie aktivieren" });
  await expect(page.getByRole("status")).toHaveText("ausgeschaltet");
  await control.click();
  await expect(control).toBeChecked();
  await expect(page.getByRole("status")).toHaveText("läuft");
  channels = 2;
  await expect(control).toBeDisabled({ timeout: 10000 });
  await expect(page.getByText("Aktive Gespräche; Ausschalten gesperrt", { exact: true })).toBeVisible();
  channels = null;
  await expect(page.getByText("Gesprächsstatus unbekannt; Ausschalten gesperrt", { exact: true })).toBeVisible({ timeout: 10000 });
  await expect(control).toBeDisabled();
  unavailable = true;
  await expect(page.getByRole("status")).toHaveText("Status unbekannt", { timeout: 10000 });
  await expect(control).toBeDisabled();
  unavailable = false;
  channels = 0;
  await expect(control).toBeEnabled({ timeout: 10000 });
  await control.click();
  await expect(control).not.toBeChecked();
  await expect(page.getByRole("status")).toHaveText("ausgeschaltet");
  expect(commands).toEqual([true, false]);
});

test("Server sperrt ein inzwischen begonnenes Gespräch", async ({ page }) => {
  let blocked = false;
  await page.route("**/api/v1/telephony/runtime", async route => {
    if (route.request().method() === "POST") {
      blocked = true;
      return route.fulfill({ status: 409, json: { detail: "Aktive Gespräche; Ausschalten gesperrt" } });
    }
    await route.fulfill({ json: {
      state: "running", services: { asterisk: true, turn: true },
      active_channels: blocked ? 1 : 0, can_stop: !blocked,
    } });
  });
  await page.goto("/tests/fixtures/telephony-control.html");
  const control = page.getByRole("switch", { name: "Telefonie aktivieren" });
  await expect(control).toBeEnabled();
  await control.click();
  await expect(control).toBeDisabled();
  await expect(control).toBeChecked();
  await expect(page.getByRole("status")).toHaveText("läuft");
  await expect(page.getByRole("alert").last()).toHaveText("Aktive Gespräche; Ausschalten gesperrt");
});
