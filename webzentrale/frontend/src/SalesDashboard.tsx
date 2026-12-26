// Copyright (c) 2026 Jörg Harzmann. Evidence-first sales comparisons, case review and frozen customer reports.
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Chip,
  Collapse,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  InputLabel,
  LinearProgress,
  MenuItem,
  Paper,
  Select,
  Snackbar,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
  Tooltip,
} from "@mui/material";
import { api, download, post, type Customer } from "./api";
import { getLocale, t, useLanguage } from "./i18n";
import UsageWidget from "./UsageWidget";
import type {
  CaseStatus,
  Confidence,
  CustomerReportMeta,
  SalesAnalysis,
  SalesAsset,
  SalesCase,
  SalesWindow,
  SalesSelection,
  SalesPeriod,
  SalesHour,
  SalesHourPair,
} from "./salesTypes";

const reasons: Record<string, string> = {
  archive_review: "Archivierte Stunde benötigt eine Nachprüfung",
  missing: "Keine Messdaten im Zeitraum",
  simulation:
    "Daten stammen aus einer Simulation, z.B. Pico Fahrstuhlsimulator o.ä.",
  coverage: "Zu wenig beobachtete Zeit",
  counter: "Zu wenig bestätigte Fahrtenzählerintervalle",
  legacy: "Qualitätsnachweis für ältere Aggregate fehlt",
  quality: "Unbekannte, geschätzte oder zeitlich unsichere Messwerte",
  pending: "Nachberechnung ausstehend",
  source_changed: "Auswertungsquelle im Vergleichszeitraum geändert",
  clock_change:
    "Nicht eindeutig paarbare Zeitumstellungsstunden ausgeschlossen",
  matched: "Zu wenige vergleichbare Stunden oder unzureichend abgedeckte Tage",
  short: "Kurzes Beobachtungsfenster; noch keine Trendaussage",
  counter_rejected: "Unplausible Zählerwechsel wurden verworfen",
  late: "Nachgelieferte Daten enthalten",
  sequence_gap: "Sequenzlücken gemeldet; Abdeckung gesondert geprüft",
  partial:
    "Teilvergleich: Nur beidseitig ausreichend belegte Stunden berücksichtigt. Datenlücken werden nicht hochgerechnet.",
  unknown: "Messqualität unbekannt",
  estimated: "Geschätzte statt gemessener Werte",
  time_unknown: "Zeitstempel fehlen",
  time_skew: "Zeitstempel sind unplausibel",
  not_paired: "Keine entsprechende Stunde im anderen Zeitraum",
};
const confidence: Record<Confidence, string> = {
  usable: "Verwendbar",
  limited: "Begrenzt",
  missing: "Keine Daten",
  simulation: "Simulation",
};
const simulated = (asset: SalesAsset) =>
  !!asset.simulation ||
  asset.current.state === "simulation" ||
  asset.reference.state === "simulation";
const statuses: Record<CaseStatus, string> = {
  review: "In Prüfung",
  confirmed: "Bestätigt",
  offer: "Angebot",
  implemented: "Umgesetzt",
  dismissed: "Verworfen",
};
const transitions: Record<CaseStatus, CaseStatus[]> = {
  review: ["confirmed", "dismissed"],
  confirmed: ["review", "offer", "implemented", "dismissed"],
  offer: ["review", "confirmed", "implemented", "dismissed"],
  implemented: ["review"],
  dismissed: ["review"],
};
const n = (value: number | null | undefined) =>
  value == null
    ? "–"
    : new Intl.NumberFormat(getLocale(), { maximumFractionDigits: 1 }).format(
        value,
      );
const date = (value: string) =>
  new Intl.DateTimeFormat(getLocale(), {
    timeZone: "Europe/Berlin",
    dateStyle: "short",
  }).format(new Date(value));
function isoDay(value: Date) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Berlin",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    })
      .formatToParts(value)
      .map((p) => [p.type, p.value]),
  );
  return `${parts.year}-${parts.month}-${parts.day}`;
}
function addDay(value: string, amount: number) {
  const day = new Date(value + "T12:00:00Z");
  day.setUTCDate(day.getUTCDate() + amount);
  return day.toISOString().slice(0, 10);
}
const clock = (value: string) =>
  new Intl.DateTimeFormat(getLocale(), {
    timeZone: "Europe/Berlin",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZoneName: "shortOffset",
  }).format(new Date(value));
const range = (start: string, end: string, unit?: string) =>
  unit === "hour" || unit === "day"
    ? clock(start) + " – " + clock(end)
    : date(start) +
      " – " +
      date(new Date(new Date(end).getTime() - 1).toISOString());
const weekday = (day: number) =>
  new Intl.DateTimeFormat(getLocale(), {
    weekday: "long",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(2026, 0, 5 + day)));
function Trust({ state }: { state: Confidence }) {
  return (
    <Chip
      size="small"
      label={t(confidence[state])}
      color={
        state === "usable"
          ? "success"
          : state === "limited"
            ? "warning"
            : state === "simulation"
              ? "info"
              : "default"
      }
      variant="outlined"
    />
  );
}

export default function SalesDashboard({
  customerId,
  customers,
  search,
  onAsset,
}: {
  customerId: string;
  customers: Customer[];
  search: string;
  onAsset: (id: string, window: SalesWindow) => void;
}) {
  const language = useLanguage(),
    cache = useQueryClient();
  const [mode, setMode] = useState("4"),
    [hourEnd, setHourEnd] = useState(""),
    [lastDay, setLastDay] = useState(() => addDay(isoDay(new Date()), -1)),
    [tab, setTab] = useState("analysis"),
    [statusFilter, setStatusFilter] = useState("active");
  const [error, setError] = useState(""),
    [success, setSuccess] = useState(""),
    [busy, setBusy] = useState(false),
    [selected, setSelected] = useState("");
  const [method, setMethod] = useState(false);
  const unit = mode === "hour" || mode === "day" || mode === "year" ? mode : "week";
  const weeks = unit === "week" ? Number(mode) : 4;
  const end = addDay(lastDay, 1);
  const query = useQuery({
    queryKey: ["sales-insights", customerId, weeks, end, unit, hourEnd],
    queryFn: () =>
      api<SalesAnalysis>(
        "/sales/insights?" +
          new URLSearchParams({
            weeks: String(weeks),
            unit,
            ...(unit === "hour"
              ? hourEnd
                ? { hour_end: hourEnd }
                : {}
              : { end }),
            ...(customerId ? { customer_id: customerId } : {}),
          }),
      ),
    refetchInterval: 60000,
  });
  const selection: SalesSelection =
    unit === "hour"
      ? { unit, hour_end: query.data?.window.end || hourEnd || undefined }
      : { unit, weeks, end };
  function changeMode(value: string) {
    setMode(value);
    if (value === "day") setLastDay(isoDay(new Date()));
    else if (value !== "hour") setLastDay(addDay(isoDay(new Date()), -1));
    if (value === "hour") setHourEnd("");
  }
  const work = useQuery({
    queryKey: ["sales-cases", customerId],
    queryFn: () =>
      api<SalesCase[]>(
        "/sales/opportunities" +
          (customerId ? "?customer_id=" + encodeURIComponent(customerId) : ""),
      ),
    refetchInterval: 60000,
  });
  useEffect(() => setSelected(""), [customerId]);
  const assets = (query.data?.assets || []).filter((a) =>
    (a.name + " " + a.address + " " + a.customer_name)
      .toLocaleLowerCase()
      .includes(search.toLocaleLowerCase()),
  );
  const ids = new Set(assets.map((a) => a.asset_id));
  const cases = (work.data || []).filter(
    (row) =>
      ids.has(row.asset_id) &&
      (statusFilter === "all" ||
        (statusFilter === "active"
          ? !["implemented", "dismissed"].includes(row.status)
          : row.status === statusFilter)),
  );
  async function capture(asset: SalesAsset, kind: string) {
    setBusy(true);
    setError("");
    try {
      const row = await post<SalesCase>("/sales/opportunities", {
        ...selection,
        asset_id: asset.asset_id,
        kind,
        evidence_hash: asset.evidence_hash,
      });
      await cache.invalidateQueries({ queryKey: ["sales-cases"] });
      setSelected(row.id);
    } catch (e) {
      setError((e as Error).message);
      void cache.invalidateQueries({ queryKey: ["sales-insights"] });
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Stack direction={{ xs: "column", sm: "row" }} gap={2} mb={2}>
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <InputLabel>{t("Vergleichsfenster")}</InputLabel>
          <Select
            label={t("Vergleichsfenster")}
            inputProps={{ "aria-label": t("Vergleichsfenster") }}
            value={mode}
            onChange={(e) => changeMode(e.target.value)}
          >
            <MenuItem value="hour">{t("Stundenvergleich")}</MenuItem>
            <MenuItem value="day">{t("Tagesvergleich")}</MenuItem>
            <MenuItem value="year">{t("365 Tage / Vorjahreszeitraum")}</MenuItem>
            {[1, 4, 12].map((value) => (
              <MenuItem key={value} value={String(value)}>
                {t("{0} Wochen", { 0: value })}
              </MenuItem>
            ))}
          </Select>
        </FormControl>
        {unit !== "hour" && unit !== "year" && (
          <TextField
            size="small"
            type="date"
            label={t("Letzter Berichtstag")}
            slotProps={{
              inputLabel: { shrink: true },
              htmlInput: {
                max:
                  unit === "day"
                    ? isoDay(new Date())
                    : addDay(isoDay(new Date()), -1),
              },
            }}
            value={lastDay}
            onChange={(e) => {
              if (e.target.value) setLastDay(e.target.value);
            }}
          />
        )}
        {unit === "hour" && (
          <Stack direction="row" flexWrap="wrap" gap={1}>
            <Button
              disabled={!query.data || query.isFetching}
              onClick={() =>
                setHourEnd(
                  new Date(
                    new Date(query.data!.window.end).getTime() - 3600000,
                  ).toISOString(),
                )
              }
            >
              {t("Stunde zurück")}
            </Button>
            <Button
              disabled={
                !hourEnd ||
                query.isFetching ||
                new Date(hourEnd).getTime() + 3600000 >
                  Math.floor(Date.now() / 3600000) * 3600000
              }
              onClick={() =>
                setHourEnd(
                  new Date(new Date(hourEnd).getTime() + 3600000).toISOString(),
                )
              }
            >
              {t("Stunde vor")}
            </Button>
            <Button
              onClick={() => {
                setHourEnd("");
                void query.refetch();
              }}
            >
              {t("Letzte abgeschlossene Stunde")}
            </Button>
          </Stack>
        )}
        <Button
          onClick={() => {
            void cache.invalidateQueries({ queryKey: ["sales-insights"] });
            void cache.invalidateQueries({ queryKey: ["sales-cases"] });
          }}
        >
          {t("Daten aktualisieren")}
        </Button>
      </Stack>
      <Alert severity="info" sx={{ mb: 2 }}>
        {t(
          unit === "year" ? "365 abgeschlossene Tage im Vergleich zu den vorherigen 365 Tagen. Unterschiedliche Wochentage und Feiertage sind nicht bereinigt; Datenlücken bleiben sichtbar." : unit === "week"
            ? "Verglichen werden abgeschlossene Tage nach gleichen Wochentagen. Datenvertrauen ist keine zugesicherte Anlagenverfügbarkeit."
            : "Stundenvergleich: vorherige Stunde. Tagesvergleich: gleiche Uhrzeiten am Vortag, heute bis zur letzten abgeschlossenen Stunde. Zeitraumende exklusiv, Europe/Berlin. Datenlücken bleiben sichtbar.",
        )}
      </Alert>
      <Button
        size="small"
        onClick={() => setMethod(!method)}
        aria-expanded={method}
      >
        {t("Vergleichsregeln anzeigen")}
      </Button>
      <Collapse in={method}>
        <Alert severity="info" sx={{ my: 2 }}>
          {t(
            unit === "week" || unit === "year"
              ? "Interne Prüfkriterien, keine Normvorgaben: mindestens 90 % beobachtete und bestätigte Zählerzeit in beiden Zeiträumen; zusätzlich ausreichend vergleichbare Stunden an jedem Tag. Trends erst ab 28 Tagen. Nutzungshinweise ab 20 % und mindestens zehn Fahrten Änderung. Ausgehend von bestätigter Nullnutzung wird keine Prozentänderung berechnet."
              : "Kurzvergleiche benötigen mindestens eine beidseitig ausreichend belegte Stunde mit gültiger Zeit und plausiblen Zählern. Bei Datenlücken wird nur die gemeinsame Datenbasis verglichen. Keine Hochrechnung und keine Trendaussage aus Stunden- oder Tagesvergleichen.",
          )}
        </Alert>
      </Collapse>
      <Typography
        variant="caption"
        display="block"
        color="text.secondary"
        mb={2}
      >
        {t(
          "Feiertage und geänderte Betriebszeiten sind nicht automatisch bereinigt",
        )}
      </Typography>
      {query.isFetching && (
        <LinearProgress aria-label={t("Auswertung wird geladen")} />
      )}
      {(query.error || work.error) && (
        <Alert severity="error">
          {t((query.error || work.error)?.message)}
        </Alert>
      )}
      {query.data && (
        <>
          <Typography variant="body2" mb={1}>
            {t("Aktueller Zeitraum")}:{" "}
            {range(
              query.data.window.start,
              query.data.window.end,
              query.data.window.unit,
            )}{" "}
            · {t("Referenzzeitraum")}:{" "}
            {range(
              query.data.window.reference_start,
              query.data.window.reference_end,
              query.data.window.unit,
            )}
          </Typography>
          <Stack direction="row" flexWrap="wrap" gap={1} mb={2}>
            <Chip
              label={t("Verwendbare Anlagen: {0}", {
                0: assets.filter(
                  (a) => a.current.data_usable ?? a.current.state === "usable",
                ).length,
              })}
            />
            <Chip
              label={t("Verfügbare Vergleiche: {0}", {
                0: assets.filter((a) => a.comparison.available).length,
              })}
            />
            <Chip
              color="info"
              variant="outlined"
              label={t("Simulationen: {0}", {
                0: assets.filter(simulated).length,
              })}
            />
          </Stack>
          <Tabs
            value={tab}
            onChange={(_, value) => setTab(value)}
            variant="scrollable"
            allowScrollButtonsMobile
            sx={{ mb: 3 }}
            aria-label={t("Vertriebsbereiche")}
          >
            <Tab value="analysis" label={t("Daten & Vergleich")} />
            <Tab value="workflow" label={t("Potenzialbearbeitung")} />
            <Tab value="reports" label={t("Kundenbericht")} />
          </Tabs>
          {tab === "analysis" &&
            assets.map((asset) => (
              <AnalysisCard
                key={asset.asset_id}
                asset={asset}
                window={query.data!.window}
                existing={work.data || []}
                busy={busy}
                onCapture={(kind) => void capture(asset, kind)}
                onCase={setSelected}
                onAsset={() => onAsset(asset.asset_id, query.data!.window)}
              />
            ))}
          {tab === "workflow" && (
            <>
              <TextField
                select
                size="small"
                label={t("Bearbeitungsstand")}
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                sx={{ minWidth: 210, mb: 2 }}
              >
                <MenuItem value="active">{t("Offene Potenziale")}</MenuItem>
                <MenuItem value="all">{t("Alle")}</MenuItem>
                {Object.entries(statuses).map(([id, label]) => (
                  <MenuItem key={id} value={id}>
                    {t(label)}
                  </MenuItem>
                ))}
              </TextField>
              {cases.map((row) => (
                <Paper key={row.id} variant="outlined" sx={{ p: 2.5, mb: 2 }}>
                  <Stack
                    direction={{ xs: "column", sm: "row" }}
                    gap={1}
                    justifyContent="space-between"
                  >
                    <Box>
                      <Typography variant="h6">
                        {row.evidence.asset.name}
                      </Typography>
                      <Typography>
                        {t(row.evidence.recommendation.title)}
                      </Typography>
                      {simulated(row.evidence.asset) && (
                        <Chip
                          size="small"
                          color="info"
                          label={t("Simulation")}
                        />
                      )}
                    </Box>
                    <Chip label={t(statuses[row.status])} />
                  </Stack>
                  <Typography variant="body2" color="text.secondary" mt={1}>
                    {row.owner || t("Noch nicht zugewiesen")} ·{" "}
                    {row.follow_up
                      ? t("Wiedervorlage") +
                        ": " +
                        date(row.follow_up + "T12:00:00Z")
                      : t("Keine Wiedervorlage")}
                  </Typography>
                  {row.follow_up &&
                    row.follow_up < isoDay(new Date()) &&
                    !["implemented", "dismissed"].includes(row.status) && (
                      <Chip
                        color="warning"
                        size="small"
                        label={t("Wiedervorlage überfällig")}
                        sx={{ mt: 1 }}
                      />
                    )}
                  <Typography
                    variant="body2"
                    sx={{ whiteSpace: "pre-wrap", my: 1 }}
                  >
                    {row.next_step}
                  </Typography>
                  <Button onClick={() => setSelected(row.id)}>
                    {t("Bearbeiten")}
                  </Button>
                </Paper>
              ))}
              {!cases.length && (
                <Alert severity="info">
                  {t(
                    "Keine Potenziale für diesen Filter. Hinweise können unter Daten & Vergleich übernommen werden.",
                  )}
                </Alert>
              )}
            </>
          )}
          {tab === "reports" && (
            <CustomerReports
              customerId={customerId}
              customers={customers}
              selection={selection}
              language={language}
              onError={setError}
              onSuccess={setSuccess}
            />
          )}
          {!assets.length && tab !== "reports" && (
            <Alert severity="info">
              {t("Keine Anlagen für diesen Filter")}
            </Alert>
          )}
        </>
      )}
      <CaseEditor
        identity={selected}
        onClose={() => setSelected("")}
        onError={setError}
        onSaved={() => {
          void cache.invalidateQueries({ queryKey: ["sales-cases"] });
          setSuccess("Potenzial gespeichert");
        }}
      />
      <Snackbar
        open={!!error}
        autoHideDuration={10000}
        onClose={() => setError("")}
      >
        <Alert severity="error" onClose={() => setError("")}>
          {t(error)}
        </Alert>
      </Snackbar>
      <Snackbar
        open={!!success}
        autoHideDuration={4000}
        onClose={() => setSuccess("")}
      >
        <Alert severity="success">{t(success)}</Alert>
      </Snackbar>
    </>
  );
}

function AnalysisCard({
  asset: a,
  window: win,
  existing,
  busy,
  onCapture,
  onCase,
  onAsset,
}: {
  asset: SalesAsset;
  window: SalesWindow;
  existing: SalesCase[];
  busy: boolean;
  onCapture: (kind: string) => void;
  onCase: (id: string) => void;
  onAsset: () => void;
}) {
  const [details, setDetails] = useState(false),
    c = a.comparison;
  const explanations = [
    ...new Set([
      ...a.current.reasons,
      ...a.current.warnings,
      ...a.reference.reasons,
      ...a.reference.warnings,
      ...c.reasons,
    ]),
  ];
  return (
    <Paper
      variant="outlined"
      sx={{ p: { xs: 2, sm: 3 }, mb: 3 }}
      className="sales-asset"
    >
      <Stack
        direction={{ xs: "column", sm: "row" }}
        gap={1}
        justifyContent="space-between"
        mb={2}
      >
        <Box>
          <Typography variant="h6">{a.name}</Typography>
          <Typography variant="caption" color="text.secondary">
            {a.customer_name} · {a.source?.name || t("Keine Auswertungsquelle")}
          </Typography>
        </Box>
        <Button onClick={onAsset}>{t("Anlage ansehen")}</Button>
      </Stack>
      {simulated(a) && (
        <Alert severity="info" sx={{ mb: 2 }}>
          {t(reasons.simulation)}
        </Alert>
      )}
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
          gap: 2,
        }}
      >
        {(
          [
            ["Aktueller Zeitraum", a.current],
            ["Referenzzeitraum", a.reference],
          ] as const
        ).map(([label, p]) => (
          <Box key={label} sx={{ p: 2, bgcolor: "#f6f9fa", borderRadius: 2 }}>
            <Stack direction="row" justifyContent="space-between" gap={1}>
              <Typography variant="subtitle2">{t(label)}</Typography>
              <Trust state={p.state} />
            </Stack>
            <Typography variant="h5" mt={1}>
              {n(p.trips)}{" "}
              <Typography component="span" variant="body2">
                {t("beobachtete Fahrten")}
              </Typography>
            </Typography>
            <Typography variant="body2">
              {t("Abdeckung")}: {n(p.coverage_pct)} % ·{" "}
              {t("Bestätigte Zählerzeit")}: {n(p.counter_coverage_pct)} %
            </Typography>
            {p.long_term&&<Typography variant="caption" display="block">{t('Geprüfte Archivstunden')}: {p.long_term.verified_hours}/{p.long_term.available_hours} · {t('Lastmittel (zeitgewichtet, geprüfte Archivstunden)')}: {n(p.long_term.weighted_load_pct)} %</Typography>}
          </Box>
        ))}
      </Box>
      {c.available ? (
        <Alert
          severity={c.partial ? "warning" : simulated(a) ? "info" : "success"}
          sx={{ my: 2 }}
        >
          {c.partial && (
            <>
              <strong>{t("Teilvergleich")}</strong>
              <br />
            </>
          )}
          {t("Vergleichbare Fahrten")}: {n(c.reference_trips)} →{" "}
          {n(c.current_trips)} · {t("Änderung")}:{" "}
          {c.delta_trips! > 0 ? "+" : ""}
          {n(c.delta_trips)}
          {c.delta_pct != null
            ? ` (${c.delta_pct > 0 ? "+" : ""}${n(c.delta_pct)} %)`
            : c.from_zero
              ? " · " +
                t("Vorher null bestätigte Fahrten; keine Prozentänderung")
              : ""}
          <br />
          {t("Vergleichbare Stunden")}: {n(c.matched_hours)} ({n(c.matched_pct)}{" "}
          %)
        </Alert>
      ) : (
        <Alert
          severity={a.current.state === "simulation" ? "info" : "warning"}
          sx={{ my: 2 }}
        >
          {t("Vergleich nicht freigegeben")}
        </Alert>
      )}
      {win.unit !== "week" && a.current.hourly_quality && (
        <Stack gap={2} sx={{ my: 2 }}>
          <HourlyCoverage period={a.current} label="Aktueller Zeitraum" />
          <HourlyCoverage period={a.reference} label="Referenzzeitraum" />
        </Stack>
      )}
      {c.hour_pairs && (
        <HourPairDetails
          pairs={c.hour_pairs}
          minimumPct={c.hour_required_counter_pct ?? 90}
          partialDay={!!win.partial_day}
        />
      )}
      {explanations.length > 0 && (
        <Box
          component="ul"
          sx={{ pl: 2.5, color: "text.secondary", fontSize: 12 }}
        >
          {explanations.map(
            (code) =>
              code !== "simulation" && (
                <li key={code}>{t(reasons[code] || code)}</li>
              ),
          )}
        </Box>
      )}
      <Button
        size="small"
        onClick={() => setDetails(!details)}
        aria-expanded={details}
      >
        {t(details ? "Details ausblenden" : "Messwerte und Profile anzeigen")}
      </Button>
      <Collapse in={details} unmountOnExit>
        <Box mt={2}>
          <Typography variant="body2" mb={2}>
            {t("Lastmittel (messpunktgewichtet)")}:{" "}
            {n(a.current.average_load_pct)} % · {t("Lastmaximum")}:{" "}
            {n(a.current.max_load_pct)} %<br />
            {t("Bestätigte Störungsbeginne")}: {n(a.current.fault_episodes)} ·{" "}
            {t("Störungsmessungen")}: {n(a.current.fault_samples)}
            <br />
            {t("Baujahr")}: {a.commissioned_year || "–"} · {t("Nennlast")}:{" "}
            {n(a.rated_load_kg)} kg
          </Typography>
          {win.unit !== "hour" && (
            <UsageWidget values={a.current.by_hour} days={win.days} asset />
          )}
          <Typography variant="subtitle2">
            {t("Zuordenbare Haltestellenankünfte")}
          </Typography>
          <Stack direction="row" flexWrap="wrap" gap={1} mt={1}>
            {Object.entries(a.current.floor_arrivals)
              .sort((a, b) => b[1] - a[1])
              .map(([floor, count]) => (
                <Chip
                  key={floor}
                  size="small"
                  label={`${t("Haltestelle")} ${floor}: ${n(count)}`}
                />
              ))}
          </Stack>
          <Typography variant="caption" color="text.secondary">
            {n(a.current.floor_assigned_trips)} / {n(a.current.trips)}{" "}
            {t("Fahrten eindeutig einer Haltestelle zugeordnet")}
          </Typography>
        </Box>
      </Collapse>
      <Divider sx={{ my: 2 }} />
      {a.recommendations.map((rec) => {
        const tracked = existing.find(
          (row) => row.asset_id === a.asset_id && row.kind === rec.kind,
        );
        return (
          <Box
            key={rec.kind}
            mb={2}
            data-testid={"sales-recommendation-" + rec.kind}
          >
            <Typography variant="subtitle2">{t(rec.title)}</Typography>
            <Typography variant="body2" color="text.secondary">
              {t(rec.next_step)}
            </Typography>
            {rec.kind === "load_review" && (
              <Typography variant="body2" mt={1}>
                {t("Lastmaximum")}: {n(a.current.max_load_pct)} % ·{" "}
                {n(a.current.load_samples)} {t("Messpunkte")}
              </Typography>
            )}
            {["service_review", "condition_review"].includes(rec.kind) && (
              <Typography variant="body2" mt={1}>
                {t("Baujahr")}: {a.commissioned_year || "–"} ·{" "}
                {t("Bestätigte Störungsbeginne")}: {n(a.current.fault_episodes)}{" "}
                · {t("Störungsmessungen")}: {n(a.current.fault_samples)}
              </Typography>
            )}
            {rec.kind === "maintenance_window" && a.quiet_window && (
              <Typography variant="body2" mt={1}>
                {weekday(a.quiet_window.weekday)} · {a.quiet_window.start_hour}
                :00–{a.quiet_window.end_hour}:00 · Ø{" "}
                {n(a.quiet_window.average_trips)} {t("Fahrten")} ·{" "}
                {n(a.quiet_window.observed_windows)}{" "}
                {t("beobachtete Zeitfenster")}
              </Typography>
            )}
            <Button
              size="small"
              disabled={busy}
              onClick={() =>
                tracked ? onCase(tracked.id) : onCapture(rec.kind)
              }
            >
              {t(tracked ? "Bearbeitung öffnen" : "Potenzial übernehmen")}
            </Button>
          </Box>
        );
      })}
      {!a.recommendations.length && (
        <Typography variant="body2" color="text.secondary">
          {t("Keine automatische Empfehlung abgeleitet")}
        </Typography>
      )}
    </Paper>
  );
}

function HourlyCoverage({
  period,
  label,
}: {
  period: SalesPeriod;
  label: string;
}) {
  return (
    <Box role="group" aria-label={t("Zeitabdeckung") + ": " + t(label)}>
      <Typography variant="subtitle2">
        {t("Zeitabdeckung")} · {t(label)}
      </Typography>
      <Stack direction="row" flexWrap="wrap" gap={0.5} mt={1}>
        {period.hourly_quality?.map((hour) => {
          const text =
            clock(hour.start) +
            " · " +
            t(confidence[hour.state]) +
            " · " +
            t("Abdeckung") +
            ": " +
            n(hour.coverage_pct) +
            " % · " +
            t("Bestätigte Zählerzeit") +
            ": " +
            n(hour.counter_coverage_pct) +
            " % · " +
            t("Fahrten") +
            ": " +
            n(hour.trips);
          return (
            <Tooltip key={hour.start} title={text}>
              <Chip
                size="small"
                variant="outlined"
                color={
                  hour.state === "usable"
                    ? "success"
                    : hour.state === "limited"
                      ? "warning"
                      : "default"
                }
                aria-label={text}
                label={new Intl.DateTimeFormat(getLocale(), {
                  timeZone: "Europe/Berlin",
                  hour: "2-digit",
                  minute: "2-digit",
                }).format(new Date(hour.start))}
              />
            </Tooltip>
          );
        })}
      </Stack>
      <Typography variant="caption" color="text.secondary">
        {t(
          "Grün: ausreichend belegt · Orange: eingeschränkt · Grau: keine Daten. Fehlende Stunden sind keine Nullnutzung.",
        )}
      </Typography>
    </Box>
  );
}

function HourPairDetails({
  pairs,
  minimumPct,
  partialDay,
}: {
  pairs: SalesHourPair[];
  minimumPct: number;
  partialDay: boolean;
}) {
  const used = pairs.filter((p) => p.included);
  const excluded = pairs.filter((p) => !p.included);
  function side(hours: SalesHour[], label: string) {
    return (
      <Box sx={{ minWidth: 0 }}>
        <Typography variant="subtitle2">{t(label)}</Typography>
        {!hours.length && (
          <Typography variant="body2">{t(reasons.not_paired)}</Typography>
        )}
        {hours.map((hour) => (
          <Box key={hour.start}>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              {clock(hour.start)} –{" "}
              {clock(
                hour.end ||
                  new Date(
                    new Date(hour.start).getTime() + 3600000,
                  ).toISOString(),
              )}
            </Typography>
            <Typography variant="body2">
              {t("Fahrten")}: {n(hour.trips)} · {t("Abdeckung")}:{" "}
              {n(hour.coverage_pct)} % · {t("Bestätigte Zählerzeit")}:{" "}
              {n(hour.counter_coverage_pct)} %
            </Typography>
            {(hour.reasons || []).map((code) => (
              <Typography key={code} variant="body2" color="text.secondary">
                {t(reasons[code] || code)}
                {code === "counter" &&
                  ` (${n(hour.counter_coverage_pct)} %; ${t("erforderlich mindestens {0} %", { 0: n(minimumPct) })})`}
                {(hour.quality?.[code] || 0) > 0 &&
                  ` (${n(hour.quality![code])} ${t("Messpunkte")})`}
                {code === "counter_rejected" && ` (${n(hour.counter_invalid)})`}
              </Typography>
            ))}
          </Box>
        ))}
      </Box>
    );
  }
  return (
    <Box
      component="section"
      aria-label={t("Stundenpaare und Ausschlussgründe")}
      sx={{ my: 2 }}
    >
      <Typography variant="subtitle1">
        {t("Stundenpaare und Ausschlussgründe")}
      </Typography>
      <Typography variant="body2" mb={1}>
        {t("Verglichen: {0} · Ausgeschlossen: {1}", {
          0: used.length,
          1: excluded.length,
        })}
        . {t("Verwendete Stundenpaare stehen zuerst.")}
      </Typography>
      {partialDay && (
        <Typography variant="caption" display="block" mb={1}>
          {t(
            "Die laufende Stunde und spätere Stunden sind nicht Teil dieses Zeitraums.",
          )}
        </Typography>
      )}
      {!pairs.length && (
        <Typography variant="body2">
          {t("Noch keine abgeschlossene Stunde im gewählten Zeitraum.")}
        </Typography>
      )}
      <Box
        role="list"
        sx={{
          maxHeight: 520,
          overflowY: "auto",
          border: "1px solid #e4eaed",
          borderRadius: 2,
        }}
      >
        {[...used, ...excluded].map((pair, index) => (
          <Box
            key={index}
            role="listitem"
            data-included={pair.included}
            sx={{
              p: 1.5,
              borderBottom: "1px solid #e4eaed",
              display: "grid",
              gridTemplateColumns: {
                xs: "1fr",
                md: "minmax(0,1fr) minmax(0,1fr) minmax(0,.7fr)",
              },
              gap: 1.5,
              overflowWrap: "anywhere",
            }}
          >
            {side(pair.current, "Aktueller Zeitraum")}
            {side(pair.reference, "Referenzzeitraum")}
            <Box>
              <Chip
                size="small"
                color={pair.included ? "success" : "warning"}
                label={t(pair.included ? "Verglichen" : "Ausgeschlossen")}
              />
              {pair.reasons.map((code) => (
                <Typography variant="body2" key={code} mt={1}>
                  {t(reasons[code] || code)}
                </Typography>
              ))}
            </Box>
          </Box>
        ))}
      </Box>
    </Box>
  );
}

function CaseEditor({
  identity,
  onClose,
  onError,
  onSaved,
}: {
  identity: string;
  onClose: () => void;
  onError: (text: string) => void;
  onSaved: () => void;
}) {
  const cache = useQueryClient(),
    query = useQuery({
      queryKey: ["sales-case", identity],
      queryFn: () => api<SalesCase>("/sales/opportunities/" + identity),
      enabled: !!identity,
      refetchOnWindowFocus: false,
      staleTime: 0,
    });
  const [draft, setDraft] = useState<{
      status: CaseStatus;
      owner: string;
      next_step: string;
      follow_up: string;
      comment: string;
      revision: number;
    }>(),
    [busy, setBusy] = useState(false);
  const initialized = useRef("");
  const [baseStatus, setBaseStatus] = useState<CaseStatus>("review");
  const [conflict, setConflict] = useState(false);
  function loadDraft(row: SalesCase) {
    setDraft({
      status: row.status,
      owner: row.owner,
      next_step: row.next_step,
      follow_up: row.follow_up || "",
      comment: row.comment,
      revision: row.revision,
    });
    setBaseStatus(row.status);
    setConflict(false);
  }
  useEffect(() => {
    if (!identity) {
      initialized.current = "";
      setDraft(undefined);
      setConflict(false);
      return;
    }
    const row = query.data;
    if (row && initialized.current !== identity) {
      initialized.current = identity;
      loadDraft(row);
    }
  }, [identity, query.data?.id]);
  async function reloadDraft() {
    setBusy(true);
    try {
      const response = await query.refetch();
      if (response.data) loadDraft(response.data);
      else if (response.error) onError(response.error.message);
    } finally {
      setBusy(false);
    }
  }
  async function save() {
    if (!draft) return;
    setBusy(true);
    try {
      await api("/sales/opportunities/" + identity, {
        method: "PATCH",
        body: JSON.stringify({ ...draft, follow_up: draft.follow_up || null }),
      });
      await cache.invalidateQueries({ queryKey: ["sales-case", identity] });
      onSaved();
      onClose();
    } catch (e) {
      if (
        (e as Error).message ===
        "Potenzial wurde zwischenzeitlich geändert; neu laden"
      )
        setConflict(true);
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const row = query.data;
  const changed =
    conflict || !!(row && draft && row.revision !== draft.revision);
  return (
    <Dialog
      open={!!identity}
      onClose={busy ? undefined : onClose}
      fullWidth
      maxWidth="md"
    >
      <DialogTitle>{t("Potenzial bearbeiten")}</DialogTitle>
      <DialogContent dividers>
        {changed && (
          <Alert
            severity="warning"
            sx={{ mb: 2 }}
            action={
              <Button disabled={busy} onClick={() => void reloadDraft()}>
                {t("Aktuellen Stand laden")}
              </Button>
            }
          >
            {t(
              "Der Vorgang wurde geändert. Deine Eingaben bleiben bis zum Neuladen erhalten; Neuladen verwirft diese Eingaben.",
            )}
          </Alert>
        )}
        {query.isPending && <LinearProgress />}
        {query.error && (
          <Alert severity="error">{t(query.error.message)}</Alert>
        )}
        {row && draft && (
          <>
            <Typography variant="h6">{row.evidence.asset.name}</Typography>
            <Typography>{t(row.evidence.recommendation.title)}</Typography>
            {simulated(row.evidence.asset) && (
              <Alert severity="info" sx={{ mt: 2 }}>
                {t(reasons.simulation)}
              </Alert>
            )}
            <Typography variant="caption" color="text.secondary">
              {t("Gespeicherter Ausgangsbefund")}:{" "}
              {range(
                row.evidence.window.start,
                row.evidence.window.end,
                row.evidence.window.unit,
              )}{" "}
              · {row.evidence.rule_version}
            </Typography>
            <Alert severity="info" sx={{ my: 2 }}>
              {t(
                "Status und Bearbeitung ändern den gespeicherten Ausgangsbefund nicht. Nachweise bleiben nachvollziehbar.",
              )}
            </Alert>
            <Box sx={{ p: 2, mb: 2, bgcolor: "#f6f9fa", borderRadius: 2 }}>
              <Stack direction="row" gap={1} alignItems="center">
                <Typography variant="subtitle2">
                  {t("Datenvertrauen")}
                </Typography>
                <Trust state={row.evidence.asset.current.state} />
              </Stack>
              <Typography variant="body2" mt={1}>
                {t("Beobachtete Fahrten")}:{" "}
                {n(row.evidence.asset.current.trips)} · {t("Abdeckung")}:{" "}
                {n(row.evidence.asset.current.coverage_pct)} % ·{" "}
                {t("Bestätigte Zählerzeit")}:{" "}
                {n(row.evidence.asset.current.counter_coverage_pct)} %
              </Typography>
              {row.evidence.asset.comparison.available && (
                <Typography variant="body2">
                  {t("Vergleichbare Fahrten")}:{" "}
                  {n(row.evidence.asset.comparison.reference_trips)} →{" "}
                  {n(row.evidence.asset.comparison.current_trips)} ·{" "}
                  {t("Vergleichbare Stunden")}:{" "}
                  {n(row.evidence.asset.comparison.matched_hours)}
                </Typography>
              )}
              <Typography variant="caption" color="text.secondary">
                {t("Auswertungsquelle")}:{" "}
                {row.evidence.asset.source?.name || "–"}
              </Typography>
            </Box>
            <Stack gap={2}>
              <TextField
                select
                label={t("Bearbeitungsstand")}
                value={draft.status}
                onChange={(e) =>
                  setDraft({ ...draft, status: e.target.value as CaseStatus })
                }
              >
                {[baseStatus, ...transitions[baseStatus]].map((state) => (
                  <MenuItem key={state} value={state}>
                    {t(statuses[state])}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label={t("Verantwortlicher")}
                value={draft.owner}
                onChange={(e) => setDraft({ ...draft, owner: e.target.value })}
                slotProps={{ htmlInput: { maxLength: 200 } }}
              />
              <TextField
                label={t("Nächster Schritt")}
                multiline
                minRows={2}
                value={draft.next_step}
                onChange={(e) =>
                  setDraft({ ...draft, next_step: e.target.value })
                }
                slotProps={{ htmlInput: { maxLength: 2000 } }}
              />
              <TextField
                type="date"
                label={t("Wiedervorlage")}
                slotProps={{ inputLabel: { shrink: true } }}
                value={draft.follow_up}
                onChange={(e) =>
                  setDraft({ ...draft, follow_up: e.target.value })
                }
              />
              <TextField
                label={t("Notiz / Abschlussbegründung")}
                multiline
                minRows={3}
                value={draft.comment}
                onChange={(e) =>
                  setDraft({ ...draft, comment: e.target.value })
                }
                helperText={t(
                  "Für umgesetzt oder verworfen ist eine Begründung erforderlich.",
                )}
                slotProps={{ htmlInput: { maxLength: 4000 } }}
              />
            </Stack>
            <Typography variant="h6" mt={3}>
              {t("Änderungshistorie")}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {t("Historie wird zwölf Monate aufbewahrt.")}
            </Typography>
            {row.history?.map((entry, index) => (
              <Box
                key={index}
                sx={{ py: 1, borderBottom: "1px solid #edf0f2" }}
              >
                <Typography variant="caption">
                  {date(entry.at)} · {entry.subject}
                </Typography>
                <Typography variant="body2">
                  {t(
                    statuses[
                      (entry.detail.after?.status ||
                        entry.detail.status) as CaseStatus
                    ] || "In Prüfung",
                  )}
                  {typeof entry.detail.after?.owner === "string"
                    ? " · " + entry.detail.after.owner
                    : ""}
                </Typography>
                {typeof entry.detail.after?.comment === "string" &&
                  entry.detail.after.comment && (
                    <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>
                      {entry.detail.after.comment}
                    </Typography>
                  )}
              </Box>
            ))}
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button disabled={busy} onClick={onClose}>
          {t("Abbrechen")}
        </Button>
        <Button
          disabled={busy || !row || !draft || changed}
          variant="contained"
          onClick={() => void save()}
        >
          {t("Speichern")}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function CustomerReports({
  customerId,
  customers,
  selection,
  language,
  onError,
  onSuccess,
}: {
  customerId: string;
  customers: Customer[];
  selection: SalesSelection;
  language: "de" | "en";
  onError: (text: string) => void;
  onSuccess: (text: string) => void;
}) {
  const cache = useQueryClient(),
    [customer, setCustomer] = useState(customerId),
    [mode, setMode] = useState("selected"),
    [month, setMonth] = useState(() => {
      const at = isoDay(new Date());
      return addDay(at.slice(0, 7) + "-01", -1).slice(0, 7);
    }),
    [reportLanguage, setReportLanguage] = useState(language),
    [busy, setBusy] = useState(false);
  useEffect(() => setCustomer(customerId), [customerId]);
  const list = useQuery({
    queryKey: ["customer-reports", customer],
    queryFn: () =>
      api<CustomerReportMeta[]>(
        "/sales/reports?customer_id=" + encodeURIComponent(customer),
      ),
    enabled: !!customer,
  });
  async function generate() {
    setBusy(true);
    try {
      const result = await post<CustomerReportMeta>("/sales/reports", {
        customer_id: customer,
        language: reportLanguage,
        ...(mode === "month" ? { month } : selection),
      });
      await cache.invalidateQueries({
        queryKey: ["customer-reports", customer],
      });
      onSuccess("Kundenbericht gespeichert");
      await download("/sales/reports/" + result.id + "/export.pdf", "pdf");
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function exportFile(id: string, extension: string) {
    try {
      await download(
        "/sales/reports/" + id + "/export." + extension,
        extension,
      );
    } catch (e) {
      onError((e as Error).message);
    }
  }
  return (
    <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 } }}>
      <Typography variant="h6">{t("Kundenbericht erstellen")}</Typography>
      <Alert severity="info" sx={{ my: 2 }}>
        {t(
          "Der Bericht enthält alle freigegebenen Anlagen des ausgewählten Kunden. Interne Vertriebsnotizen sind nicht enthalten. Ein gespeicherter Bericht bleibt unverändert.",
        )}
      </Alert>
      <Stack direction={{ xs: "column", md: "row" }} gap={2} flexWrap="wrap">
        <TextField
          select
          label={t("Kunde")}
          sx={{ minWidth: 200 }}
          value={customer}
          onChange={(e) => setCustomer(e.target.value)}
        >
          <MenuItem value="">{t("Kunde auswählen")}</MenuItem>
          {customers.map((c) => (
            <MenuItem key={c.id} value={c.id}>
              {c.name}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label={t("Berichtszeitraum")}
          sx={{ minWidth: 200 }}
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <MenuItem value="selected">
            {t("Gewähltes Vergleichsfenster")}
          </MenuItem>
          <MenuItem value="month">
            {t("Abgeschlossener Kalendermonat")}
          </MenuItem>
        </TextField>
        {mode === "month" && (
          <TextField
            type="month"
            label={t("Berichtsmonat")}
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            slotProps={{
              inputLabel: { shrink: true },
              htmlInput: {
                max: addDay(isoDay(new Date()).slice(0, 7) + "-01", -1).slice(
                  0,
                  7,
                ),
              },
            }}
          />
        )}
        <TextField
          select
          label={t("Berichtssprache")}
          value={reportLanguage}
          onChange={(e) => setReportLanguage(e.target.value as "de" | "en")}
          sx={{ minWidth: 150 }}
        >
          <MenuItem value="de">Deutsch</MenuItem>
          <MenuItem value="en">English</MenuItem>
        </TextField>
        <Button
          variant="contained"
          disabled={!customer || busy || (mode === "month" && !month)}
          onClick={() => void generate()}
        >
          {t(
            busy
              ? "Bericht wird erstellt …"
              : "Speichern und PDF herunterladen",
          )}
        </Button>
      </Stack>
      <Typography
        variant="caption"
        display="block"
        color="text.secondary"
        mt={2}
      >
        {t(
          mode === "month" || !selection.unit || selection.unit === "week"
            ? "Die Referenz verwendet gleich viele Tage mit gleichen Wochentagen; sie entspricht nicht zwingend dem vorherigen Kalendermonat."
            : "Stundenvergleich: vorherige Stunde. Tagesvergleich: gleiche Uhrzeiten am Vortag, heute bis zur letzten abgeschlossenen Stunde. Zeitraumende exklusiv, Europe/Berlin. Datenlücken bleiben sichtbar.",
        )}
      </Typography>
      <Divider sx={{ my: 3 }} />
      <Typography variant="h6" mb={1}>
        {t("Gespeicherte Kundenberichte")}
      </Typography>
      {list.error && <Alert severity="error">{t(list.error.message)}</Alert>}
      {list.data?.map((row) => (
        <Box key={row.id} sx={{ py: 2, borderBottom: "1px solid #edf0f2" }}>
          <Stack
            direction={{ xs: "column", sm: "row" }}
            gap={1}
            alignItems={{ sm: "center" }}
          >
            <Box flex={1}>
              <Typography variant="body2">
                {range(row.window.start, row.window.end, row.window.unit)} ·{" "}
                {row.language === "de" ? "Deutsch" : "English"}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {t("Erstellt")}: {date(row.created_at)} · {row.rule_version}
              </Typography>
            </Box>
            <Button onClick={() => void exportFile(row.id, "pdf")}>PDF</Button>
            <Button onClick={() => void exportFile(row.id, "csv")}>CSV</Button>
          </Stack>
        </Box>
      ))}
      {customer && list.data?.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          {t("Noch keine gespeicherten Berichte")}
        </Typography>
      )}
    </Paper>
  );
}
