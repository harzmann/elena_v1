import { test, expect } from "@playwright/test";
import { usageProfile } from "../src/usageProfiles";

test("Profiles use Berlin's calendar at month and weekday boundaries", () => {
  const values = {"2026-03-31T22:00:00Z": 3, "2026-04-05T22:00:00Z": 7};
  const hours = usageProfile(values, "day"), week = usageProfile(values, "week"), month = usageProfile(values, "month");
  expect(hours[0]).toBe(10); // CEST midnight, not the UTC date/hour.
  expect(week[2]).toBe(3); // Wednesday, April 1.
  expect(week[0]).toBe(7); // Monday, April 6.
  expect(month[0]).toBe(3);
  expect(month[5]).toBe(7);
  expect(month).toHaveLength(31);
});

test("Repeated autumn hours are summed and missing bins remain zero", () => {
  const values = {"2026-10-25T00:00:00Z": 4, "2026-10-25T01:00:00Z": 6};
  for (const mode of ["day", "week", "month"] as const)
    expect(usageProfile(values, mode).reduce((a,b) => a+b, 0)).toBe(10);
  expect(usageProfile(values, "day")[2]).toBe(10);
  expect(usageProfile(values, "week")[6]).toBe(10);
  expect(usageProfile({}, "month").every(value => value === 0)).toBeTruthy();
});
