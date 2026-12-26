// Copyright (c) 2026 Jörg Harzmann. Archive navigation, retention hold and inspection workflow acceptance.
import { test, expect } from "@playwright/test";

test('year selection requests the long-term window and explains its alignment',async({page})=>{
 let requested=false;
 await page.route('**/api/v1/incidents**',r=>r.fulfill({json:[]}));
 await page.route('**/api/v1/sales/insights**',r=>{
  const u=new URL(r.request().url()),year=u.searchParams.get('unit')==='year';requested=year;
  return r.fulfill({json:{rule_version:'sales-1.4',policy:{},generated_at:new Date().toISOString(),assets:[],limitations:[],window:{unit:year?'year':'week',days:year?365:28,start:'2025-12-17T23:00:00Z',end:'2026-12-17T23:00:00Z',reference_start:'2024-12-17T23:00:00Z',reference_end:'2025-12-17T23:00:00Z',timezone:'Europe/Berlin'}}});
 });
 await page.goto('/');await page.getByLabel('Lokales Entwicklungspasswort').fill(process.env.ELENA_E2E_PASSWORD||'local-pilot-browser-test');await page.getByRole('button',{name:'Entwicklungsumgebung öffnen',exact:true}).click();
 await page.getByRole('button',{name:'Vertrieb & Potenziale',exact:true}).click();await page.getByLabel('Vergleichsfenster',{exact:true}).click();await page.getByRole('option',{name:'365 Tage / Vorjahreszeitraum',exact:true}).click();
 await expect(page.getByText('365 abgeschlossene Tage im Vergleich zu den vorherigen 365 Tagen. Unterschiedliche Wochentage und Feiertage sind nicht bereinigt; Datenlücken bleiben sichtbar.',{exact:true})).toBeVisible();expect(requested).toBe(true);
 await expect(page.getByLabel('Letzter Berichtstag',{exact:true})).toHaveCount(0);
});

test("archive exposes incomplete evidence and a versioned inspection workflow", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const at = new Date().toISOString();
  let updates = 0;
  await page.route("**/api/v1/incidents**", (r) => r.fulfill({ json: [] }));
  await page.route("**/api/v1/calls", (r) => r.fulfill({ json: [] }));
  await page.route("**/api/v1/operators/workspace", (r) =>
    r.fulfill({
      json: {
        operators: [],
        queue: [],
        sessions: [],
        runtime_known: true,
        presence_seconds: 45,
        server_time: at,
      },
    }),
  );
  const row: any = {
    id: "archive-test",
    customer_id: "customer",
    asset_id: "asset",
    device_id: "device",
    kind: "fault",
    title: "Archivierter Pico-Fehler",
    status: "open",
    source_kind: "telemetry_fault",
    opened_at: at,
    revision: 1,
    event_count: 1,
    legal_hold: false,
    integrity_verified: true,
    snapshot: {
      context: {
        asset: { name: "Pico-Anlage" },
        device: { name: "Pico", kind: "pico" },
      },
      fault: { onset_known: false, code: { value: 5 } },
    },
    events: [
      {
        id: "one",
        position: 1,
        action: "fault.observation_updated",
        actor: "archive",
        occurred_at: at,
        detail: { reason: "unknown onset" },
      },
    ],
    events_more: false,
    windows: [
      {
        id: "pending-proof",
        kind: "trigger",
        starts_at: at,
        ends_at: at,
        status: "pending",
        verified: false,
        records: 0,
        coverage: {},
      },
    ],
    documents: [],
  };
  await page.route("**/api/v1/archive/**", async (route) => {
    const u = new URL(route.request().url()),
      body = route.request().postDataJSON();
    if (u.pathname.endsWith("/readiness"))
      return route.fulfill({
        json: {
          current_raw_days: 30,
          verified_hours: 24,
          hours_needing_review: 2,
          pending_hours: 1,
          pending_sources: 0,
          pending_evidence_windows: 1,
          source_errors: 0,
          ready_for_72h: false,
        },
      });
    if (route.request().method() === "POST" && u.pathname.endsWith("/cases")) {
      expect(body.kind).toBe("inspection");
      expect(body.checklist[0].text).toBe("Notruf testen");
      Object.assign(row, {
        id: "archive-inspection",
        kind: "inspection",
        title: body.title,
        source_kind: "manual",
        revision: 2,
        snapshot: {
          context: row.snapshot.context,
          work: { checklist: body.checklist, note: body.note },
        },
      });
      return route.fulfill({ status: 201, json: row });
    }
    if (route.request().method() === "PATCH") {
      expect(body.status).toBe("closed");
      expect(body.reason).toBe("Funktion geprüft");
      expect(body.checklist[0].result).toBe("pass");
      updates++;
      row.status = "closed";
      row.revision++;
      row.snapshot.work = {
        ...row.snapshot.work,
        checklist: body.checklist,
        reason: body.reason,
      };
      return route.fulfill({ json: row });
    }
    return route.fulfill({ json: u.pathname.endsWith("/cases") ? [row] : row });
  });
  await page.goto("/");
  await page
    .getByLabel("Lokales Entwicklungspasswort")
    .fill(process.env.ELENA_E2E_PASSWORD || "local-pilot-browser-test");
  await page
    .getByRole("button", { name: "Entwicklungsumgebung öffnen", exact: true })
    .click();
  await page.getByRole("button", { name: "Vorgänge", exact: true }).click();
  await page
    .getByRole("tab", { name: "Archiv & Wartungen", exact: true })
    .click();
  await expect(
    page.getByText("Rohdaten: mindestens 30 Tage", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Stunden zur Nachprüfung: 2", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Archivvorgang öffnen", exact: true })
    .click();
  const drawer = page.locator(".MuiDrawer-paper").last();
  await expect(drawer).toContainText("der tatsächliche Beginn ist unbekannt");
  await expect(drawer).toContainText("Daten stammen aus einer Simulation");
  await expect(
    drawer.getByRole("button", {
      name: "Messbeleg herunterladen",
      exact: true,
    }),
  ).toBeDisabled();
  await drawer.getByRole("button", { name: "Schließen", exact: true }).click();
  await page
    .getByRole("button", { name: "Wartung / Prüfung anlegen", exact: true })
    .click();
  const dialog = page.getByRole("dialog", {
    name: "Wartung / Prüfung anlegen",
    exact: true,
  });
  await dialog.getByLabel("Vorgangsart", { exact: true }).click();
  await page.getByRole("option", { name: "Prüfung", exact: true }).click();
  await dialog.getByLabel("Titel", { exact: true }).fill("Pico Jahresprüfung");
  await dialog
    .getByLabel("Checkliste – ein Prüfpunkt pro Zeile", { exact: true })
    .fill("Notruf testen");
  await dialog.getByRole("button", { name: "Anlegen", exact: true }).click();
  await expect(
    drawer.getByRole("heading", { name: "Pico Jahresprüfung", exact: true }),
  ).toBeVisible();
  await drawer.getByLabel("Prüfergebnis", { exact: true }).click();
  await page.getByRole("option", { name: "Bestanden", exact: true }).click();
  await drawer.getByLabel("Bearbeitungsstatus", { exact: true }).click();
  await page
    .getByRole("option", { name: "Abgeschlossen", exact: true })
    .click();
  await expect(
    drawer.getByRole("button", { name: "Bearbeitung speichern", exact: true }),
  ).toBeDisabled();
  await drawer
    .getByLabel("Begründung / Befund", { exact: true })
    .fill("Funktion geprüft");
  await drawer
    .getByRole("button", { name: "Bearbeitung speichern", exact: true })
    .click();
  await expect(
    drawer.getByRole("button", { name: "Bearbeitung speichern", exact: true }),
  ).toHaveCount(0);
  expect(updates).toBe(1);
  expect(errors).toEqual([]);
  await page.screenshot({
    path: "test-results/archive-inspection.png",
    fullPage: true,
  });
});
