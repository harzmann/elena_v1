// Copyright (c) 2026 Jörg Harzmann. Scoped service archive, verified evidence and versioned inspection checklists.
import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Drawer,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import {
  api,
  post,
  download,
  type Asset,
  type Device,
  type Customer,
  type Me,
} from "./api";
import { t, getLocale, useLanguage } from "./i18n";

type Item = {
  id: string;
  text: string;
  result: "pending" | "pass" | "fail" | "na";
  note: string;
};
type Row = {
  id: string;
  customer_id?: string;
  asset_id?: string;
  device_id?: string;
  kind: string;
  title: string;
  status: string;
  source_kind: string;
  opened_at: string;
  closed_at?: string;
  due_at?: string;
  revision: number;
  event_count: number;
  legal_hold: boolean;
};
type Detail = Row & {
  integrity_verified: boolean;
  snapshot: {
    context?: {
      asset?: { name: string };
      device?: { name: string; kind: string };
    };
    work?: {
      checklist: Item[];
      note: string;
      reason?: string;
      next_due_at?: string;
    };
    fault?: {
      onset_known: boolean;
      observed_end?: string;
      code?: { value: unknown };
    };
    source?: { resolution?: string };
    [key: string]: unknown;
  };
  events: {
    id: string;
    position: number;
    action: string;
    actor: string;
    occurred_at: string;
    detail: Record<string, unknown>;
  }[];
  events_more: boolean;
  windows: {
    id: string;
    kind: string;
    starts_at: string;
    ends_at: string;
    status: string;
    verified: boolean;
    records: number;
    coverage: Record<string, unknown>;
  }[];
  documents: { id: string; name: string; size: number; digest: string }[];
};
type Ready = {
  current_raw_days: number;
  verified_hours: number;
  hours_needing_review: number;
  pending_hours: number;
  pending_sources: number;
  pending_evidence_windows: number;
  archive_cases: number;
  source_errors: number;
  ready_for_72h: boolean;
};
const kinds: Record<string, string> = {
  alarm: "Notruf",
  control: "Kontrollruf",
  fault: "Fehlerbeobachtung",
  identity: "Anruferidentifikation",
  call: "Rufversuch",
  maintenance: "Wartung",
  inspection: "Prüfung",
};
const states: Record<string, string> = {
  open: "Offen",
  in_progress: "In Bearbeitung",
  closed: "Abgeschlossen",
  resolved: "Wiederherstellung beobachtet",
  superseded: "Bewertung durch Nachlieferung geändert",
};
const results: Record<Item["result"], string> = {
  pending: "Noch offen",
  pass: "Bestanden",
  fail: "Abweichung",
  na: "Nicht zutreffend",
};
const windows: Record<string, string> = {
  trigger: "Auslösung",
  recovery: "Wiederherstellung",
  closure: "Abschluss",
};
const windowStates: Record<string, string> = {
  pending: "Nachweis wird vorbereitet",
  verified: "Gespeicherte Messwerte geprüft",
  unavailable: "Keine Rohdaten mehr verfügbar",
  error: "Nachweisprüfung fehlgeschlagen",
};
const actions: Record<string, string> = {
  "work.created": "Vorgang angelegt",
  "work.open": "Bearbeitung aktualisiert",
  "work.in_progress": "Bearbeitung begonnen",
  "work.closed": "Bearbeitung abgeschlossen",
  "archive.note": "Archivnotiz",
  "archive.document_added": "Dokument ergänzt",
  "archive.hold_changed": "Aufbewahrungssperre geändert",
  "source.updated": "Quellvorgang gesichert",
  "fault.observation_updated": "Fehlerbewertung aktualisiert",
  "evidence.verified": "Messbeleg geprüft",
  "evidence.unavailable": "Fehlender Messbeleg dokumentiert",
  "source.assignment_changed": "Zuordnung geändert – Nachprüfung erforderlich",
};
const stamp = (value?: string) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";

export default function ArchiveDashboard({
  assets,
  devices,
  customers,
}: {
  assets: Asset[];
  devices: Device[];
  customers: Customer[];
}) {
  useLanguage();
  const cache = useQueryClient();
  const [search, setSearch] = useState(""),
    [customer, setCustomer] = useState(""),
    [asset, setAsset] = useState(""),
    [kind, setKind] = useState(""),
    [status, setStatus] = useState(""),
    [offset, setOffset] = useState(0),
    [selected, setSelected] = useState(""),
    [create, setCreate] = useState(false),
    [error, setError] = useState("");
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/me") });
  const admin = !!me.data?.roles.includes("operator_admin");
  const ready = useQuery({
    queryKey: ["archive-readiness"],
    queryFn: () => api<Ready>("/archive/readiness"),
    enabled: admin,
    refetchInterval: 30000,
  });
  const query = useQuery({
    queryKey: ["archive-cases", search, customer, asset, kind, status, offset],
    queryFn: () =>
      api<Row[]>(
        "/archive/cases?" +
          new URLSearchParams({
            q: search,
            offset: String(offset),
            limit: "50",
            ...(customer ? { customer_id: customer } : {}),
            ...(asset ? { asset_id: asset } : {}),
            ...(kind ? { kind } : {}),
            ...(status ? { status } : {}),
          }),
      ),
    refetchInterval: 15000,
  });
  useEffect(() => setOffset(0), [search, customer, asset, kind, status]);
  async function changed() {
    await cache.invalidateQueries({ queryKey: ["archive-cases"] });
    await cache.invalidateQueries({ queryKey: ["archive-readiness"] });
  }
  return (
    <Stack spacing={2}>
      <Alert severity="info">
        {t(
          "Langzeitauswertungen und Vorgangsbelege werden parallel aufgebaut. Die 72-Stunden-Löschung ist noch nicht freigegeben; fehlende oder ungeprüfte Nachweise bleiben sichtbar.",
        )}
      </Alert>
      {ready.data && (
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Stack direction="row" flexWrap="wrap" gap={1}>
            <Chip
              label={t("Rohdaten: mindestens {0} Tage", {
                0: ready.data.current_raw_days,
              })}
            />
            <Chip
              label={t("Geprüfte Stunden: {0}", {
                0: ready.data.verified_hours,
              })}
            />
            <Chip
              color={ready.data.hours_needing_review ? "warning" : "default"}
              label={t("Stunden zur Nachprüfung: {0}", {
                0: ready.data.hours_needing_review,
              })}
            />
            <Chip
              label={t("Nachweise ausstehend: {0}", {
                0: ready.data.pending_evidence_windows,
              })}
            />
            <Chip
              label={t("Quellvorgänge ausstehend: {0}", {
                0: ready.data.pending_sources,
              })}
            />
          </Stack>
          {!!ready.data.source_errors && (
            <Alert severity="warning" sx={{ mt: 1 }}>
              {t("Archivaufträge mit Fehlern: {0}", {
                0: ready.data.source_errors,
              })}
            </Alert>
          )}
        </Paper>
      )}
      {(error || query.error || ready.error) && (
        <Alert severity="error" onClose={() => setError("")}>
          {t(error || query.error?.message || ready.error?.message)}
        </Alert>
      )}
      <Stack direction={{ xs: "column", md: "row" }} flexWrap="wrap" gap={1}>
        <TextField
          size="small"
          label={t("Archiv durchsuchen")}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <TextField
          select
          size="small"
          label={t("Kunde")}
          value={customer}
          sx={{ minWidth: 200 }}
          onChange={(e) => {
            setCustomer(e.target.value);
            setAsset("");
          }}
        >
          <MenuItem value="">{t("Alle freigegebenen Kunden")}</MenuItem>
          {customers.map((c) => (
            <MenuItem key={c.id} value={c.id}>
              {c.name}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          size="small"
          label={t("Anlage")}
          value={asset}
          sx={{ minWidth: 200 }}
          onChange={(e) => setAsset(e.target.value)}
        >
          <MenuItem value="">{t("Alle Anlagen")}</MenuItem>
          {assets
            .filter((a) => !customer || a.customer_id === customer)
            .map((a) => (
              <MenuItem key={a.id} value={a.id}>
                {a.name}
              </MenuItem>
            ))}
        </TextField>
        <TextField
          select
          size="small"
          label={t("Vorgangsart")}
          value={kind}
          sx={{ minWidth: 170 }}
          onChange={(e) => setKind(e.target.value)}
        >
          <MenuItem value="">{t("Alle Vorgangsarten")}</MenuItem>
          {Object.entries(kinds).map(([v, label]) => (
            <MenuItem key={v} value={v}>
              {t(label)}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          size="small"
          label={t("Status")}
          value={status}
          sx={{ minWidth: 190 }}
          onChange={(e) => setStatus(e.target.value)}
        >
          <MenuItem value="">{t("Alle Status")}</MenuItem>
          {Object.entries(states).map(([v, label]) => (
            <MenuItem key={v} value={v}>
              {t(label)}
            </MenuItem>
          ))}
        </TextField>
        <Button variant="contained" onClick={() => setCreate(true)}>
          {t("Wartung / Prüfung anlegen")}
        </Button>
      </Stack>
      {!query.isPending && !query.data?.length && (
        <Typography>{t("Keine passenden Archivvorgänge.")}</Typography>
      )}
      {query.data?.map((row) => (
        <Paper
          component="article"
          variant="outlined"
          key={row.id}
          sx={{ p: 2 }}
        >
          <Stack spacing={1}>
            <Stack direction="row" flexWrap="wrap" gap={1}>
              <Chip size="small" label={t(kinds[row.kind] || row.kind)} />
              <Chip size="small" label={t(states[row.status] || row.status)} />
              {row.legal_hold && (
                <Chip
                  size="small"
                  color="warning"
                  label={t("Aufbewahrung gesperrt")}
                />
              )}
            </Stack>
            <Typography variant="h6">{row.title}</Typography>
            <Typography variant="body2">
              {[
                customers.find((c) => c.id === row.customer_id)?.name,
                assets.find((a) => a.id === row.asset_id)?.name,
              ]
                .filter(Boolean)
                .join(" · ")}
            </Typography>
            <Typography variant="caption">
              {t("Erfasst")}: {stamp(row.opened_at)} · {t("Abschluss")}:{" "}
              {stamp(row.closed_at)}
              {row.due_at && (
                <>
                  {" "}
                  · {t("Fällig")}: {stamp(row.due_at)}
                </>
              )}
            </Typography>
            <Box>
              <Button variant="outlined" onClick={() => setSelected(row.id)}>
                {t("Archivvorgang öffnen")}
              </Button>
            </Box>
          </Stack>
        </Paper>
      ))}
      <Box>
        <Button
          disabled={!offset}
          onClick={() => setOffset(Math.max(0, offset - 50))}
        >
          {t("Zurück")}
        </Button>
        {t("Seite {0}", { 0: offset / 50 + 1 })}
        <Button
          disabled={(query.data?.length || 0) < 50}
          onClick={() => setOffset(offset + 50)}
        >
          {t("Weiter")}
        </Button>
      </Box>
      {create && (
        <NewWork
          assets={assets}
          devices={devices}
          initial={asset}
          onClose={() => setCreate(false)}
          onCreated={(id) => {
            setCreate(false);
            setSelected(id);
            void changed();
          }}
        />
      )}
      {selected && (
        <ArchiveDetail
          identity={selected}
          admin={admin}
          onClose={() => setSelected("")}
          onChange={changed}
        />
      )}
    </Stack>
  );
}

function NewWork({
  assets,
  devices,
  initial,
  onClose,
  onCreated,
}: {
  assets: Asset[];
  devices: Device[];
  initial: string;
  onClose: () => void;
  onCreated: (id: string) => void;
}) {
  const [asset, setAsset] = useState(initial || assets[0]?.id || ""),
    [device, setDevice] = useState(""),
    [kind, setKind] = useState("maintenance"),
    [title, setTitle] = useState(""),
    [due, setDue] = useState(""),
    [checklist, setChecklist] = useState(""),
    [note, setNote] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function save() {
    setBusy(true);
    setError("");
    try {
      const row = await post<Row>("/archive/cases", {
        asset_id: asset,
        device_id: device || null,
        kind,
        title,
        due_at: due ? new Date(due).toISOString() : null,
        note,
        checklist: checklist
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean)
          .map((text) => ({
            id: crypto.randomUUID(),
            text,
            result: "pending",
            note: "",
          })),
      });
      onCreated(row.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog open onClose={() => !busy && onClose()} maxWidth="sm" fullWidth>
      <DialogTitle>{t("Wartung / Prüfung anlegen")}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          {error && <Alert severity="error">{t(error)}</Alert>}
          <TextField
            select
            label={t("Anlage")}
            value={asset}
            onChange={(e) => {
              setAsset(e.target.value);
              setDevice("");
            }}
          >
            {assets.map((a) => (
              <MenuItem value={a.id} key={a.id}>
                {a.name}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            select
            label={t("Gerät (optional)")}
            value={device}
            onChange={(e) => setDevice(e.target.value)}
          >
            <MenuItem value="">{t("Ohne Gerät")}</MenuItem>
            {devices
              .filter((d) => d.asset_id === asset)
              .map((d) => (
                <MenuItem value={d.id} key={d.id}>
                  {d.name}
                </MenuItem>
              ))}
          </TextField>
          <TextField
            select
            label={t("Vorgangsart")}
            value={kind}
            onChange={(e) => setKind(e.target.value)}
          >
            <MenuItem value="maintenance">{t("Wartung")}</MenuItem>
            <MenuItem value="inspection">{t("Prüfung")}</MenuItem>
          </TextField>
          <TextField
            label={t("Titel")}
            value={title}
            inputProps={{ maxLength: 240 }}
            onChange={(e) => setTitle(e.target.value)}
          />
          <TextField
            type="datetime-local"
            label={t("Fällig")}
            slotProps={{ inputLabel: { shrink: true } }}
            value={due}
            onChange={(e) => setDue(e.target.value)}
          />
          <TextField
            multiline
            minRows={3}
            label={t("Checkliste – ein Prüfpunkt pro Zeile")}
            value={checklist}
            onChange={(e) => setChecklist(e.target.value)}
            helperText={t("Prüfungen benötigen mindestens einen Prüfpunkt.")}
          />
          <TextField
            multiline
            label={t("Auftrag / Bemerkung")}
            value={note}
            inputProps={{ maxLength: 4000 }}
            onChange={(e) => setNote(e.target.value)}
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button disabled={busy} onClick={onClose}>
          {t("Abbrechen")}
        </Button>
        <Button
          disabled={
            busy ||
            !asset ||
            !title.trim() ||
            (kind === "inspection" && !checklist.trim())
          }
          onClick={() => void save()}
          variant="contained"
        >
          {t("Anlegen")}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function ArchiveDetail({
  identity,
  admin,
  onClose,
  onChange,
}: {
  identity: string;
  admin: boolean;
  onClose: () => void;
  onChange: () => Promise<void>;
}) {
  const [offset, setOffset] = useState(0),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [note, setNote] = useState(""),
    [reason, setReason] = useState(""),
    [status, setStatus] = useState("open"),
    [items, setItems] = useState<Item[]>([]),
    [nextDue, setNextDue] = useState("");
  const query = useQuery({
    queryKey: ["archive-detail", identity, offset],
    queryFn: () =>
      api<Detail>(`/archive/cases/${identity}?offset=${offset}&limit=50`),
    refetchInterval: 15000,
  });
  const row = query.data;
  useEffect(() => {
    if (row) {
      setItems(row.snapshot.work?.checklist || []);
      setStatus(row.status);
      const due = row.snapshot.work?.next_due_at;
      setNextDue(
        due
          ? new Date(
              new Date(due).getTime() -
                new Date(due).getTimezoneOffset() * 60000,
            )
              .toISOString()
              .slice(0, 16)
          : "",
      );
    }
  }, [identity, row?.revision]);
  async function action(run: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await run();
      await query.refetch();
      await onChange();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const manual = row?.source_kind === "manual",
    editable = manual && row?.status !== "closed";
  const simulation =
    row?.snapshot.context?.device?.kind === "pico" ||
    JSON.stringify(row?.snapshot || {}).includes('"simulated"');
  return (
    <Drawer anchor="right" open onClose={onClose}>
      <Box sx={{ width: { xs: "100vw", sm: 640 }, p: 3 }}>
        <Stack spacing={2}>
          <Stack direction="row" justifyContent="space-between">
            <Typography variant="overline">
              {t("Vorgangs- & Fehlerarchiv")}
            </Typography>
            <Button onClick={onClose}>{t("Schließen")}</Button>
          </Stack>
          {(error || query.error) && (
            <Alert severity="error">{t(error || query.error?.message)}</Alert>
          )}
          {row && (
            <>
              <Typography variant="h5">{row.title}</Typography>
              <Typography>
                {row.snapshot.context?.asset?.name} ·{" "}
                {row.snapshot.context?.device?.name}
              </Typography>
              <Stack direction="row" flexWrap="wrap" gap={1}>
                <Chip label={t(kinds[row.kind] || row.kind)} />
                <Chip label={t(states[row.status] || row.status)} />
                <Chip
                  color="success"
                  variant="outlined"
                  label={t("Journal geprüft")}
                />
                {row.legal_hold && (
                  <Chip color="warning" label={t("Aufbewahrung gesperrt")} />
                )}
              </Stack>
              <Typography variant="caption">
                {t("Erfasst")}: {stamp(row.opened_at)} · {t("Abschluss")}:{" "}
                {stamp(row.closed_at)} · {t("Revision")}: {row.revision}
              </Typography>
              {simulation && (
                <Alert severity="info">
                  {t(
                    "Daten stammen aus einer Simulation, z.B. Pico Fahrstuhlsimulator o.ä.",
                  )}
                </Alert>
              )}
              {row.snapshot.fault && (
                <Alert
                  severity={row.snapshot.fault.onset_known ? "info" : "warning"}
                >
                  {t(
                    row.snapshot.fault.onset_known
                      ? "Fehlerbeginn durch vorherigen Normalzustand belegt."
                      : "Fehlerzustand beobachtet; der tatsächliche Beginn ist unbekannt.",
                  )}{" "}
                  {t("Fehlercode")}:{" "}
                  {String(row.snapshot.fault.code?.value ?? "–")}
                </Alert>
              )}
              {row.snapshot.source?.resolution && (
                <Typography>{row.snapshot.source.resolution}</Typography>
              )}
              {row.snapshot.work?.note && (
                <Typography sx={{ whiteSpace: "pre-wrap" }}>
                  {row.snapshot.work.note}
                </Typography>
              )}
              {row.snapshot.work?.reason && (
                <Alert severity="info">{row.snapshot.work.reason}</Alert>
              )}
              {manual && (
                <>
                  <TextField
                    select
                    label={t("Bearbeitungsstatus")}
                    value={status}
                    disabled={!editable || busy}
                    onChange={(e) => setStatus(e.target.value)}
                  >
                    {["open", "in_progress", "closed"].map((s) => (
                      <MenuItem key={s} value={s}>
                        {t(states[s])}
                      </MenuItem>
                    ))}
                  </TextField>
                  {items.map((item, index) => (
                    <Paper key={item.id} variant="outlined" sx={{ p: 2 }}>
                      <Stack spacing={1}>
                        <Typography>
                          {index + 1}. {item.text}
                        </Typography>
                        <TextField
                          size="small"
                          select
                          label={t("Prüfergebnis")}
                          value={item.result}
                          disabled={!editable || busy}
                          onChange={(e) =>
                            setItems(
                              items.map((x) =>
                                x.id === item.id
                                  ? {
                                      ...x,
                                      result: e.target.value as Item["result"],
                                    }
                                  : x,
                              ),
                            )
                          }
                        >
                          {Object.entries(results).map(([v, label]) => (
                            <MenuItem key={v} value={v}>
                              {t(label)}
                            </MenuItem>
                          ))}
                        </TextField>
                        <TextField
                          multiline
                          size="small"
                          label={t("Befund / Nachweis")}
                          value={item.note}
                          disabled={!editable || busy}
                          inputProps={{ maxLength: 2000 }}
                          onChange={(e) =>
                            setItems(
                              items.map((x) =>
                                x.id === item.id
                                  ? { ...x, note: e.target.value }
                                  : x,
                              ),
                            )
                          }
                        />
                      </Stack>
                    </Paper>
                  ))}
                  {editable && (
                    <TextField
                      type="datetime-local"
                      label={t("Nächste Fälligkeit (optional)")}
                      slotProps={{ inputLabel: { shrink: true } }}
                      value={nextDue}
                      onChange={(e) => setNextDue(e.target.value)}
                    />
                  )}
                  {row.snapshot.work?.next_due_at && (
                    <Typography>
                      {t("Nächste Fälligkeit")}:{" "}
                      {stamp(row.snapshot.work.next_due_at)}
                    </Typography>
                  )}
                </>
              )}
              {(editable || admin) && (
                <TextField
                  multiline
                  label={t("Begründung / Befund")}
                  helperText={t(
                    "Für Abschluss und Aufbewahrungssperre erforderlich.",
                  )}
                  value={reason}
                  inputProps={{ maxLength: 2000 }}
                  onChange={(e) => setReason(e.target.value)}
                />
              )}
              <Stack direction="row" flexWrap="wrap" gap={1}>
                {editable && (
                  <Button
                    disabled={busy || (status === "closed" && !reason.trim())}
                    variant="contained"
                    onClick={() =>
                      void action(() =>
                        api("/archive/cases/" + identity, {
                          method: "PATCH",
                          body: JSON.stringify({
                            revision: row.revision,
                            status,
                            checklist: items,
                            reason,
                            next_due_at: nextDue
                              ? new Date(nextDue).toISOString()
                              : null,
                          }),
                        }),
                      )
                    }
                  >
                    {t("Bearbeitung speichern")}
                  </Button>
                )}
                {admin && (
                  <Button
                    disabled={busy || !reason.trim()}
                    onClick={() =>
                      void action(() =>
                        post("/archive/cases/" + identity + "/hold", {
                          hold: !row.legal_hold,
                          reason,
                        }),
                      )
                    }
                  >
                    {t(
                      row.legal_hold
                        ? "Aufbewahrungssperre aufheben"
                        : "Aufbewahrung sperren",
                    )}
                  </Button>
                )}
                <Button
                  disabled={busy}
                  onClick={() =>
                    void action(() =>
                      download(
                        "/archive/cases/" + identity + "/export.json",
                        "json",
                      ),
                    )
                  }
                >
                  {t("Vorgang exportieren")}
                </Button>
              </Stack>
              <Divider />
              <Typography variant="h6">{t("Messbelege")}</Typography>
              <Typography variant="body2">
                {t(
                  "Prüfsummen bestätigen die gespeicherten Werte. Sie beweisen keine lückenlose Messung; Abdeckung und Datenlücken werden separat ausgewiesen.",
                )}
              </Typography>
              {!row.windows.length && (
                <Typography variant="body2">
                  {t("Für diesen Vorgang sind keine Messfenster hinterlegt.")}
                </Typography>
              )}
              {row.windows.map((w) => (
                <Paper key={w.id} variant="outlined" sx={{ p: 2 }}>
                  <Stack spacing={1}>
                    <Typography>
                      {t(windows[w.kind] || w.kind)} · {stamp(w.starts_at)} –{" "}
                      {stamp(w.ends_at)}
                    </Typography>
                    <Chip
                      size="small"
                      color={
                        w.verified
                          ? "success"
                          : w.status === "pending"
                            ? "default"
                            : "warning"
                      }
                      label={t(windowStates[w.status] || w.status)}
                    />
                    <Typography variant="caption">
                      {t("Messwerte")}: {w.records} ·{" "}
                      {t("Größte beobachtete Lücke (s)")}:{" "}
                      {String(w.coverage.largest_observed_gap_seconds ?? "–")}
                    </Typography>
                    <Button
                      disabled={!w.verified || busy}
                      onClick={() =>
                        void action(() =>
                          download(
                            "/archive/windows/" + w.id + "/download",
                            "jsonl",
                          ),
                        )
                      }
                    >
                      {t("Messbeleg herunterladen")}
                    </Button>
                  </Stack>
                </Paper>
              ))}
              <Divider />
              <Typography variant="h6">{t("Dokumente & Befunde")}</Typography>
              {row.documents.map((doc) => (
                <Box key={doc.id}>
                  <Button
                    onClick={() =>
                      void action(() =>
                        download(
                          "/archive/documents/" + doc.id,
                          doc.name.split(".").pop() || "bin",
                        ),
                      )
                    }
                  >
                    {doc.name} ({Math.ceil(doc.size / 1024)} KiB)
                  </Button>
                  <Typography
                    variant="caption"
                    display="block"
                    sx={{ overflowWrap: "anywhere" }}
                  >
                    SHA-256: {doc.digest}
                  </Typography>
                </Box>
              ))}
              <Button component="label" disabled={busy}>
                {t("Dokument hinzufügen (max. 5 MiB)")}
                <input
                  hidden
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.docx,.xlsx"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) {
                      const form = new FormData();
                      form.append("file", file);
                      void action(() =>
                        api("/archive/cases/" + identity + "/documents", {
                          method: "POST",
                          body: form,
                        }),
                      );
                    }
                    e.target.value = "";
                  }}
                />
              </Button>
              <Divider />
              <Typography variant="h6">{t("Verlauf & Notizen")}</Typography>
              {row.events.map((event) => (
                <Box
                  key={event.id}
                  sx={{
                    borderLeft: "2px solid",
                    borderColor: "divider",
                    pl: 2,
                  }}
                >
                  <Typography variant="caption">
                    #{event.position} · {stamp(event.occurred_at)} ·{" "}
                    {t(actions[event.action] || event.action)} · {event.actor}
                  </Typography>
                  {!!(
                    event.detail.text ||
                    (event.detail.note as { text?: string } | undefined)?.text
                  ) && (
                    <Typography sx={{ whiteSpace: "pre-wrap" }}>
                      {String(
                        event.detail.text ||
                          (event.detail.note as { text?: string }).text,
                      )}
                    </Typography>
                  )}
                  <Box component="details">
                    <Typography component="summary" variant="caption">
                      {t("Technischer Nachweis")}
                    </Typography>
                    <Box
                      component="pre"
                      sx={{
                        whiteSpace: "pre-wrap",
                        overflowWrap: "anywhere",
                        fontSize: 11,
                        maxHeight: 240,
                        overflow: "auto",
                      }}
                    >
                      {JSON.stringify(event.detail, null, 2)}
                    </Box>
                  </Box>
                </Box>
              ))}
              <Stack direction="row">
                <Button
                  disabled={!offset}
                  onClick={() => setOffset(Math.max(0, offset - 50))}
                >
                  {t("Zurück")}
                </Button>
                <Button
                  disabled={!row.events_more}
                  onClick={() => setOffset(offset + 50)}
                >
                  {t("Weitere Ereignisse")}
                </Button>
              </Stack>
              <TextField
                multiline
                label={t("Archivnotiz ergänzen")}
                value={note}
                inputProps={{ maxLength: 4000 }}
                onChange={(e) => setNote(e.target.value)}
              />
              <Button
                disabled={busy || !note.trim()}
                onClick={() =>
                  void action(async () => {
                    await post("/archive/cases/" + identity + "/notes", {
                      text: note,
                    });
                    setNote("");
                  })
                }
              >
                {t("Notiz speichern")}
              </Button>
            </>
          )}
        </Stack>
      </Box>
    </Drawer>
  );
}
