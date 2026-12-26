// Copyright (c) 2026 Jörg Harzmann. ELENA usage profiles use the site's reporting timezone.
export type UsagePeriod = "day" | "week" | "month";
export function usageProfile(values: Record<string, number>, period: UsagePeriod): number[] {
  const bins = Array.from({ length: period === "day" ? 24 : period === "week" ? 7 : 31 }, () => 0);
  const calendar = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Berlin", year: "numeric", month: "numeric", day: "numeric",
    hour: "numeric", hourCycle: "h23",
  });
  for (const [timestamp, count] of Object.entries(values)) {
    const date = new Date(timestamp);
    if (!Number.isFinite(date.getTime()) || !Number.isFinite(count) || count < 0) continue;
    const parts = Object.fromEntries(calendar.formatToParts(date).map(p => [p.type, p.value]));
    const weekday = (new Date(Date.UTC(+parts.year, +parts.month - 1, +parts.day)).getUTCDay() + 6) % 7;
    const index = period === "day" ? +parts.hour : period === "week" ? weekday : +parts.day - 1;
    bins[index] += count;
  }
  return bins;
}
