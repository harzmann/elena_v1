// Copyright (c) 2026 Jörg Harzmann. Central authorized device inventory with administrative filters and existing lifecycle controls.
import { useState } from "react";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  Chip,
  InputAdornment,
  LinearProgress,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { ExpandMore, Search } from "@mui/icons-material";
import type { Asset, Customer, Device } from "./api";
import { DeviceManagement } from "./DeviceManagement";
import {
  dataInterfaceName as interfaceLabel,
  filterInventory,
  initialInventoryFilters,
  inventoryRows,
  kindName as deviceKindLabel,
  simulatedDevice,
  type InventoryFilters,
} from "./deviceInventory";
import { getLocale, t } from "./i18n";
const dataInterfaceName = (protocol?: string | null) =>
  interfaceLabel(protocol, t);
const kindName = (kind: string) => deviceKindLabel(kind, t);

const stamp = (value?: string) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";
export default function DeviceOverview({
  devices,
  assets,
  customers,
  loading,
  error,
  onAsset,
  onRegister,
}: {
  devices: Device[];
  assets: Asset[];
  customers: Customer[];
  loading: boolean;
  error: boolean;
  onAsset: (asset: Asset) => void;
  onRegister?: () => void;
}) {
  const [filters, setFilters] = useState(initialInventoryFilters);
  const update = (patch: Partial<InventoryFilters>) =>
    setFilters((current) => ({ ...current, ...patch }));
  const customer = customers.some((row) => row.id === filters.customer)
    ? filters.customer
    : "";
  const availableAssets = assets.filter(
    (row) => !customer || row.customer_id === customer,
  );
  const asset = availableAssets.some((row) => row.id === filters.asset)
    ? filters.asset
    : "";
  const effective = { ...filters, customer, asset };
  const rows = inventoryRows(devices, assets, customers),
    shown = filterInventory(rows, effective, getLocale(), t);
  const compare = new Intl.Collator(getLocale(), {
    numeric: true,
    sensitivity: "base",
  }).compare;
  const choices = (key: "manufacturer" | "model") =>
    Array.from(
      new Set([
        ...devices
          .map((d) => d[key]?.trim())
          .filter((value): value is string => !!value),
        ...(filters[key].startsWith("value:") ? [filters[key].slice(6)] : []),
      ]),
    )
      .sort(compare)
      .map((value) => ({ value: "value:" + value, label: value }));
  const protocols = Array.from(
    new Set(
      devices
        .map((d) => d.data_interface)
        .filter((value): value is string => !!value),
    ),
  ).sort(compare);
  if (
    filters.dataInterface.startsWith("value:") &&
    !protocols.includes(filters.dataInterface.slice(6))
  )
    protocols.push(filters.dataInterface.slice(6));
  const moreCount = (
    ["manufacturer", "kind", "phone", "telemetry", "checks", "access"] as const
  ).filter((key) => !!filters[key]).length;
  const active = !!(
    filters.search ||
    filters.serial ||
    customer ||
    asset ||
    filters.model ||
    filters.dataInterface ||
    filters.archive !== "all" ||
    moreCount
  );
  const select = (
    key: keyof InventoryFilters,
    label: string,
    options: { value: string; label: string }[],
    allLabel = "Alle",
  ) => (
    <TextField
      select
      size="small"
      fullWidth
      label={t(label)}
      value={effective[key]}
      onChange={(event) =>
        update({
          [key]: event.target.value,
          ...(key === "customer" ? { asset: "" } : {}),
        })
      }
      SelectProps={{
        SelectDisplayProps: {
          "aria-label": t(label),
          "aria-labelledby": undefined,
        },
      }}
    >
      {key !== "sort" && <MenuItem value="">{t(allLabel)}</MenuItem>}
      {options.map((option) => (
        <MenuItem key={option.value} value={option.value}>
          {option.label}
        </MenuItem>
      ))}
    </TextField>
  );
  return (
    <Stack className="device-inventory" spacing={2}>
      <Paper variant="outlined" sx={{ p: { xs: 2, md: 3 } }}>
        <Stack spacing={2}>
          <TextField
            fullWidth
            size="small"
            label={t("Geräte suchen")}
            placeholder={t(
              "Name, Seriennummer, Modell, Kunde, Anlage oder Kennung …",
            )}
            value={filters.search}
            onChange={(event) => update({ search: event.target.value })}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <Search fontSize="small" />
                  </InputAdornment>
                ),
              },
            }}
          />
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: {
                xs: "1fr",
                sm: "repeat(2,minmax(0,1fr))",
                lg: "repeat(3,minmax(0,1fr))",
              },
              gap: 2,
            }}
          >
            {select(
              "customer",
              "Kunde",
              [...customers]
                .sort((a, b) => compare(a.name, b.name))
                .map((row) => ({
                  value: row.id,
                  label:
                    row.name +
                    (row.archived_at ? " · " + t("Kunde archiviert") : ""),
                })),
              "Alle freigegebenen Kunden",
            )}
            {select(
              "asset",
              "Anlage",
              [...availableAssets]
                .sort((a, b) => compare(a.name, b.name))
                .map((row) => ({
                  value: row.id,
                  label:
                    row.name +
                    (row.archived_at ? " · " + t("Anlage archiviert") : ""),
                })),
              "Alle freigegebenen Anlagen",
            )}
            <TextField
              size="small"
              label={t("Seriennummer")}
              value={filters.serial}
              onChange={(event) => update({ serial: event.target.value })}
              placeholder={t("Vollständig oder teilweise")}
            />
            {select("model", "Modell", [
              { value: "missing", label: t("Nicht angegeben") },
              ...choices("model"),
            ])}
            {select("dataInterface", "Datenschnittstelle", [
              { value: "missing", label: t("Nicht gemeldet") },
              ...protocols.map((value) => ({
                value: "value:" + value,
                label: dataInterfaceName(value),
              })),
            ])}
            <TextField
              select
              size="small"
              label={t("Archivstatus")}
              value={filters.archive}
              onChange={(event) => update({ archive: event.target.value })}
              SelectProps={{
                SelectDisplayProps: {
                  "aria-label": t("Archivstatus"),
                  "aria-labelledby": undefined,
                },
              }}
            >
              <MenuItem value="all">{t("Alle Geräte")}</MenuItem>
              <MenuItem value="active">
                {t("Nicht archivierte Geräte")}
              </MenuItem>
              <MenuItem value="archived">{t("Archivierte Geräte")}</MenuItem>
            </TextField>
          </Box>
          <Accordion
            disableGutters
            elevation={0}
            sx={{
              border: "1px solid",
              borderColor: "divider",
              borderRadius: 1,
              "&:before": { display: "none" },
            }}
          >
            <AccordionSummary expandIcon={<ExpandMore />}>
              <Typography variant="body2">
                {moreCount
                  ? t("Weitere Filter ({0} aktiv)", { "0": moreCount })
                  : t("Weitere Filter")}
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: {
                    xs: "1fr",
                    sm: "repeat(2,minmax(0,1fr))",
                    lg: "repeat(3,minmax(0,1fr))",
                  },
                  gap: 2,
                }}
              >
                {select("manufacturer", "Hersteller", [
                  { value: "missing", label: t("Nicht angegeben") },
                  ...choices("manufacturer"),
                ])}
                {select(
                  "kind",
                  "Gerätetyp",
                  [
                    ...new Set([
                      ...devices.map((d) => d.kind),
                      ...(filters.kind ? [filters.kind] : []),
                    ]),
                  ]
                    .sort(compare)
                    .map((value) => ({ value, label: kindName(value) })),
                )}
                {select("phone", "Telefonieprotokoll", [
                  { value: "p100", label: "P100" },
                  { value: "sip", label: "SIP" },
                  { value: "none", label: t("Ohne konfigurierte Telefonie") },
                  { value: "missing", label: t("Nicht gemeldet") },
                ])}
                {select("telemetry", "Telemetriestatus", [
                  { value: "current", label: t("Telemetrie aktuell") },
                  { value: "missing", label: t("Keine aktuellen Daten") },
                ])}
                {select("checks", "Kontrollrufstatus", [
                  { value: "overdue", label: t("Kontrollruf überfällig") },
                  { value: "enabled", label: t("Überwachung eingeschaltet") },
                  { value: "disabled", label: t("Überwachung ausgeschaltet") },
                ])}
                {select("access", "Gerätezugang", [
                  { value: "enabled", label: t("Aktiviert") },
                  { value: "disabled", label: t("Deaktiviert") },
                ])}
              </Box>
            </AccordionDetails>
          </Accordion>
          <Typography variant="caption" color="text.secondary">
            {t(
              "Datenschnittstelle: letzte gemeldete Erfassung oder Importquelle. Telefonie: konfigurierte Protokolle; kein Nachweis einer aktuellen Verbindung.",
            )}
          </Typography>
          <Stack
            direction="row"
            flexWrap="wrap"
            gap={1}
            alignItems="center"
            justifyContent="space-between"
          >
            <Typography variant="body2" role="status">
              {t("{0} von {1} freigegebenen Geräten", {
                "0": shown.length,
                "1": rows.length,
              })}
            </Typography>
            <Stack direction="row" flexWrap="wrap" gap={1}>
              <Button
                onClick={() => setFilters(initialInventoryFilters())}
                disabled={!active && filters.sort === "name"}
              >
                {t("Filter zurücksetzen")}
              </Button>
              {onRegister && (
                <Button variant="outlined" onClick={onRegister}>
                  {t("Gerät registrieren")}
                </Button>
              )}
            </Stack>
          </Stack>
        </Stack>
      </Paper>
      <Alert severity="info">
        {t(
          "Die Filter ändern ausschließlich diese Übersicht. Notruf- und Kontrollrufüberwachung berücksichtigen weiterhin alle Geräte.",
        )}
      </Alert>
      {loading && <LinearProgress aria-label={t("Geräte werden geladen")} />}
      {error && (
        <Alert severity="error">
          {t(
            "Die Geräteübersicht konnte nicht vollständig geladen werden. Bitte aktualisieren.",
          )}
        </Alert>
      )}
      {!loading && !error && rows.length !== devices.length && (
        <Alert severity="warning">
          {t(
            "Für einige Geräte fehlen freigegebene Zuordnungsdaten. Bitte aktualisieren.",
          )}
        </Alert>
      )}
      <Box sx={{ maxWidth: 320, alignSelf: "flex-end", width: "100%" }}>
        {select("sort", "Sortierung", [
          { value: "name", label: t("Gerätename A–Z") },
          { value: "customer", label: t("Kunde / Anlage") },
          { value: "model", label: t("Modell") },
          { value: "serial", label: t("Seriennummer") },
          { value: "latest", label: t("Letzte Telemetrie zuerst") },
        ])}
      </Box>
      {!loading && !error && !shown.length && (
        <Paper variant="outlined" sx={{ p: 3, textAlign: "center" }}>
          <Typography>
            {t("Keine Geräte für diese Suche und Filter gefunden.")}
          </Typography>
          {active && (
            <Button onClick={() => setFilters(initialInventoryFilters())}>
              {t("Filter zurücksetzen")}
            </Button>
          )}
        </Paper>
      )}
      {shown.map(({ device: d, asset: a, customer: c }) => (
        <Paper
          component="article"
          aria-label={d.name}
          className="inventory-device"
          key={d.id}
          variant="outlined"
          sx={{
            p: { xs: 2, md: 3 },
            display: "grid",
            gridTemplateColumns: {
              xs: "minmax(0,1fr)",
              lg: "minmax(0,1fr) minmax(0,1fr) minmax(240px,0.9fr)",
            },
            gap: 2,
            overflowWrap: "anywhere",
          }}
        >
          <Stack spacing={1}>
            <Typography component="h2" variant="h6">
              {d.name}
            </Typography>
            <Stack direction="row" flexWrap="wrap" gap={1}>
              <Chip size="small" label={kindName(d.kind)} />
              {simulatedDevice(d) && (
                <Chip size="small" variant="outlined" label={t("Simulation")} />
              )}
            </Stack>
            <Typography variant="body2">
              {t("Hersteller")}: {d.manufacturer || t("Nicht angegeben")}
            </Typography>
            <Typography variant="body2">
              {t("Modell")}: {d.model || t("Nicht angegeben")}
            </Typography>
            <Typography variant="body2">
              {t("Seriennummer")}: {d.serial_number || t("Nicht angegeben")}
            </Typography>
            {d.installation_location && (
              <Typography variant="body2">
                {t("Einbauort")}: {d.installation_location}
              </Typography>
            )}
          </Stack>
          <Stack spacing={1}>
            <Typography variant="caption" color="text.secondary">
              {t("Kunde / Anlage")}
            </Typography>
            <Typography variant="body2" fontWeight={600}>
              {c.name}
            </Typography>
            <Button
              size="small"
              sx={{
                alignSelf: "flex-start",
                textAlign: "left",
                justifyContent: "flex-start",
              }}
              onClick={() => onAsset(a)}
              aria-label={t("Anlagenkarte öffnen: {0}", { "0": a.name })}
            >
              {a.name}
            </Button>
            <Typography variant="caption" color="text.secondary">
              {a.address || a.building}
            </Typography>
            <Stack direction="row" flexWrap="wrap" gap={1}>
              {c.archived_at && (
                <Chip size="small" label={t("Kunde archiviert")} />
              )}
              {a.archived_at && (
                <Chip size="small" label={t("Anlage archiviert")} />
              )}
            </Stack>
            <Typography variant="body2">
              {t("Datenschnittstelle")}: {dataInterfaceName(d.data_interface)}
            </Typography>
            <Typography variant="body2">
              {t("Telefonie (konfiguriert)")}:{" "}
              {d.voice_interfaces
                ? d.voice_interfaces.length
                  ? d.voice_interfaces
                      .map((value) => value.toUpperCase())
                      .join(" · ")
                  : t("Ohne konfigurierte Telefonie")
                : t("Nicht gemeldet")}
            </Typography>
            {d.p100_id && (
              <Typography variant="caption">
                {t("P100-Kennung")}: {d.p100_id}
              </Typography>
            )}
            {d.sip_endpoint && (
              <Typography variant="caption">
                {t("SIP-Endpunkt")}: {d.sip_endpoint}
              </Typography>
            )}
          </Stack>
          <Stack spacing={1}>
            <Chip
              size="small"
              variant="outlined"
              sx={{ alignSelf: "flex-start" }}
              color={d.online ? "success" : "default"}
              label={t(
                d.online ? "Telemetrie aktuell" : "Keine aktuellen Daten",
              )}
            />
            {d.check_overdue && (
              <Chip
                size="small"
                color="warning"
                sx={{ alignSelf: "flex-start" }}
                label={t("Kontrollruf überfällig")}
              />
            )}
            {d.enabled === false && (
              <Chip
                size="small"
                sx={{ alignSelf: "flex-start" }}
                label={t("Gerätezugang deaktiviert")}
              />
            )}
            <Typography variant="caption">
              {t("Letzte Telemetrie")}: {stamp(d.last_seen)}
            </Typography>
            <Typography variant="caption">
              {t(
                d.check_calls_enabled
                  ? "Kontrollruf fällig: {0}"
                  : "Kontrollrufüberwachung deaktiviert",
                { "0": stamp(d.check_due_at) },
              )}
            </Typography>
            <DeviceManagement device={d} />
          </Stack>
        </Paper>
      ))}
    </Stack>
  );
}
