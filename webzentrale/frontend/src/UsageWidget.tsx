// Copyright (c) 2026 Jörg Harzmann. Shared ELENA usage profile widget.
import { useMemo, useState } from "react";
import { Alert, Box, Chip, LinearProgress, Paper, Stack, Tab, Tabs, Tooltip, Typography } from "@mui/material";
import { getLocale, t } from "./i18n";
import { usageProfile, type UsagePeriod } from "./usageProfiles";

export default function UsageWidget({ values, days, asset = false, loading = false, error = false }: {
  values: Record<string, number>; days: number; asset?: boolean; loading?: boolean; error?: boolean;
}) {
  const [period, setPeriod] = useState<UsagePeriod>("day");
  const bins = useMemo(() => usageProfile(values, period), [values, period]), max = Math.max(1, ...bins);
  const number = (value: number) => new Intl.NumberFormat(getLocale()).format(value);
  const weekdays = Array.from({length: 7}, (_, index) => new Intl.DateTimeFormat(getLocale(), { weekday: "short", timeZone: "UTC" }).format(new Date(Date.UTC(2026, 0, 5 + index))));
  const label = (index: number) => period === "day" ? `${String(index).padStart(2, "0")}:00–${String(index+1).padStart(2,"0")}:00` : period === "week" ? weekdays[index] : t("Kalendertag {0}", {0: index+1});
  const caption = period === "day" ? t("Fahrten nach Tagesstunde") : period === "week" ? t("Fahrten nach Wochentag") : t("Fahrten nach Kalendertag");
  return <Paper elevation={0} className="panel usage-widget" aria-label={t("Nutzungsverlauf")}>
    <Stack direction="row" justifyContent="space-between" alignItems="center" className="panel-heading" gap={1}>
      <Box><Typography variant="h6">{t("Nutzungsverlauf")}</Typography><Typography variant="caption" color="text.secondary">{asset ? t("Fahrten dieser Anlage") : t("Fahrten über alle ausgewählten Anlagen")}</Typography></Box>
      <Chip size="small" variant="outlined" label={t("{0} Tage", {0: days})} />
    </Stack>
    <Tabs value={period} onChange={(_, value: UsagePeriod) => setPeriod(value)} variant="fullWidth" aria-label={t("Nutzungsprofil auswählen")}>
      <Tab value="day" label={t("Tag")} /><Tab value="week" label={t("Woche")} /><Tab value="month" label={t("Monat")} />
    </Tabs>
    {loading && <LinearProgress aria-label={t("Nutzungsdaten werden geladen")} />}
    {error ? <Alert severity="error">{t("Nutzungsdaten konnten nicht geladen werden.")}</Alert> : <Box className="chart" role="tabpanel" aria-label={caption}>
      <Box className="chart-bars">
        {bins.map((value, index) => <Tooltip key={index} title={`${label(index)} · ${number(value)} ${t("Fahrten")}`} enterTouchDelay={0}>
          <Box className="bar-slot" tabIndex={0} aria-label={`${label(index)}: ${number(value)} ${t("Fahrten")}`}>
            <Box className="bar" style={{height: Math.max(value ? 4 : 1, value/max*140)}} />
            <span>{period === "day" ? index%4 === 0 ? String(index).padStart(2,"0") : "" : period === "week" ? weekdays[index] : index === 0 || ((index+1)%5 === 0 && index !== 29) || index === 30 ? index+1 : ""}</span>
          </Box>
        </Tooltip>)}
      </Box>
      <Stack direction="row" justifyContent="space-between" gap={1}><Typography variant="caption" color="text.secondary">Europe/Berlin</Typography><Typography variant="caption" color="text.secondary">{caption}</Typography></Stack>
      <Typography variant="caption" color="text.secondary" display="block" mt={1}>{t("Summen im gewählten Zeitraum. Fehlende Daten bedeuten keine nachgewiesene Nichtnutzung.")}</Typography>
    </Box>}
  </Paper>;
}
