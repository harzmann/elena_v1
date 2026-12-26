// Copyright (c) 2026 Jörg Harzmann. Device records and reversible archive independent of emergency monitoring.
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
  LinearProgress,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import { api, post, type Asset, type Device } from "./api";
import { getLocale, t } from "./i18n";

const preservation =
  "Anlagenzuordnung, Gerätezugänge, historische Daten sowie Kontrollruf- und Notrufüberwachung bleiben erhalten. Die Archivierung ändert nur den Verwaltungsstatus.";
const fields = {
  name: "Gerätename",
  manufacturer: "Hersteller",
  model: "Modell",
  serial_number: "Seriennummer",
  installation_location: "Einbauort",
  notes: "Hinweise zum Gerät",
};
type Field = keyof typeof fields;
type Draft = Record<Field, string>;
type History = {
  at: string;
  subject: string;
  action: string;
  detail: { fields?: string[]; reason?: string };
};
const actions: Record<string, string> = {
  "device.created": "Gerät angelegt",
  "device.updated": "Gerätedaten geändert",
  "device.archived": "Gerät archiviert",
  "device.restored": "Gerät wiederhergestellt",
};
const stamp = (value?: string | null) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";
const draftOf = (device: Device) =>
  Object.fromEntries(
    (Object.keys(fields) as Field[]).map((key) => [key, device[key] || ""]),
  ) as Draft;
function failure(error: unknown) {
  const message = (error as Error).message;
  try {
    const issues = JSON.parse(message);
    if (Array.isArray(issues))
      return issues
        .map(
          (issue) =>
            (issue.loc || [])
              .filter((key: unknown) => key !== "body")
              .map((key: string | number) =>
                typeof key === "number"
                  ? String(key + 1)
                  : t(fields[key as Field] || key),
              )
              .join(" · ") +
            ": " +
            t(
              String(issue.msg || "Ungültige Eingabe").replace(
                /^Value error, /,
                "",
              ),
            ),
        )
        .join("; ");
  } catch {
    /* API text errors use the language catalogue. */
  }
  return t(message);
}
export function DeviceManagement({ device }: { device: Device }) {
  const qc = useQueryClient(),
    [edit, setEdit] = useState(false),
    [operation, setOperation] = useState<{
      restore: boolean;
      revision: number;
    }>(),
    [reason, setReason] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [conflict, setConflict] = useState(false);
  const refresh = async () => {
    await Promise.all([
      qc.invalidateQueries({ queryKey: ["devices"] }),
      qc.invalidateQueries({ queryKey: ["device-detail", device.id] }),
      qc.invalidateQueries({ queryKey: ["device-history", device.id] }),
    ]);
  };
  async function archive() {
    setBusy(true);
    setError("");
    try {
      await post(
        `/devices/${device.id}/${operation!.restore ? "restore" : "archive"}`,
        { revision: operation!.revision, reason },
      );
      await refresh();
      setOperation(undefined);
    } catch (e) {
      setError(failure(e));
      setConflict(
        (e as Error).message.includes("zwischenzeitlich") ||
          (e as Error).message.includes("bereits archiviert") ||
          (e as Error).message.includes("nicht archiviert"),
      );
    } finally {
      setBusy(false);
    }
  }
  async function reload() {
    setBusy(true);
    try {
      const current = await api<Device>(`/devices/${device.id}`);
      qc.setQueryData<Device[]>(["devices"], (rows) =>
        rows?.map((row) => (row.id === current.id ? current : row)),
      );
      setOperation({
        restore: !!current.archived_at,
        revision: current.revision!,
      });
      setConflict(false);
      setError("");
    } catch (e) {
      setError(failure(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Stack spacing={1} mt={1}>
      {device.archived_at && (
        <Box>
          <Chip size="small" label={t("Gerät archiviert")} sx={{ mr: 1 }} />
          <Typography variant="caption">{stamp(device.archived_at)}</Typography>
          {device.archive_reason && (
            <Typography
              variant="body2"
              sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
            >
              {device.archive_reason}
            </Typography>
          )}
          <Typography variant="caption" display="block">
            {t("Archiviert · Überwachungsstatus unverändert")}
          </Typography>
        </Box>
      )}
      {(device.can_edit || device.can_archive) && (
        <Stack direction="row" flexWrap="wrap" gap={1}>
          {device.can_edit && (
            <Button size="small" onClick={() => setEdit(true)}>
              {t("Gerät bearbeiten")}
            </Button>
          )}
          {device.can_archive && (
            <Button
              size="small"
              onClick={() => {
                setOperation({
                  restore: !!device.archived_at,
                  revision: device.revision!,
                });
                setReason("");
                setError("");
                setConflict(false);
              }}
            >
              {t(
                device.archived_at
                  ? "Gerät wiederherstellen"
                  : "Gerät archivieren",
              )}
            </Button>
          )}
        </Stack>
      )}
      {edit && (
        <DeviceEditor identity={device.id} onClose={() => setEdit(false)} />
      )}
      <Dialog
        open={!!operation}
        onClose={() => {
          if (!busy) setOperation(undefined);
        }}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>
          {t(
            operation?.restore ? "Gerät wiederherstellen" : "Gerät archivieren",
          )}
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2} pt={1}>
            <Typography fontWeight={600}>{device.name}</Typography>
            <Alert severity="info">{t(preservation)}</Alert>
            <TextField
              label={t("Begründung")}
              disabled={busy}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              required
              multiline
              minRows={2}
              inputProps={{ maxLength: 2000 }}
            />
            {error && <Alert severity="error">{error}</Alert>}
            {conflict && (
              <Button disabled={busy} onClick={reload}>
                {t("Aktuellen Stand laden")}
              </Button>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button disabled={busy} onClick={() => setOperation(undefined)}>
            {t("Abbrechen")}
          </Button>
          <Button
            disabled={busy || conflict || !reason.trim()}
            onClick={archive}
          >
            {t(operation?.restore ? "Wiederherstellen" : "Archivieren")}
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  );
}

function DeviceEditor({
  identity,
  onClose,
}: {
  identity: string;
  onClose: () => void;
}) {
  const qc = useQueryClient(),
    [base, setBase] = useState<Device>(),
    [draft, setDraft] = useState<Draft>(),
    [tab, setTab] = useState(0),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [conflict, setConflict] = useState(false),
    [dirty, setDirty] = useState(false);
  const detail = useQuery({
    queryKey: ["device-detail", identity],
    queryFn: () => api<Device>(`/devices/${identity}`),
    refetchOnWindowFocus: false,
    staleTime: 0,
  });
  const history = useQuery({
    queryKey: ["device-history", identity],
    queryFn: () => api<History[]>(`/devices/${identity}/history`),
    enabled: tab === 2,
    refetchOnWindowFocus: false,
  });
  useEffect(() => {
    if (detail.data && !detail.isFetching && !base) {
      setBase(detail.data);
      setDraft(draftOf(detail.data));
    }
  }, [detail.data, detail.isFetching, base]);
  const close = () => {
    if (
      !busy &&
      (!dirty || window.confirm(t("Ungespeicherte Änderungen verwerfen?")))
    )
      onClose();
  };
  async function reload() {
    setBusy(true);
    try {
      const result = await detail.refetch();
      if (result.error) throw result.error;
      if (result.data) {
        const current = result.data;
        qc.setQueryData<Device[]>(["devices"], (rows) =>
          rows?.map((row) => (row.id === current.id ? current : row)),
        );
        setBase(current);
        setDraft(draftOf(current));
        setDirty(false);
        setConflict(false);
        setError("");
      }
    } catch (e) {
      setError(failure(e));
    } finally {
      setBusy(false);
    }
  }
  async function save() {
    setBusy(true);
    setError("");
    try {
      await api(`/devices/${identity}`, {
        method: "PATCH",
        body: JSON.stringify({
          ...draft,
          asset_id: base!.asset_id,
          revision: base!.revision,
        }),
      });
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["devices"] }),
        qc.invalidateQueries({ queryKey: ["device-detail", identity] }),
        qc.invalidateQueries({ queryKey: ["device-history", identity] }),
      ]);
      onClose();
    } catch (e) {
      setError(failure(e));
      setConflict((e as Error).message.includes("zwischenzeitlich"));
    } finally {
      setBusy(false);
    }
  }
  const asset = qc
    .getQueryData<Asset[]>(["assets"])
    ?.find((row) => row.id === base?.asset_id);
  return (
    <Dialog open onClose={close} fullWidth maxWidth="sm">
      <DialogTitle>{t("Gerät bearbeiten")}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} pt={1}>
          {detail.isFetching && <LinearProgress />}
          {detail.isError && (
            <Alert severity="error">
              {failure(detail.error)}
              <Button onClick={reload}>{t("Erneut versuchen")}</Button>
            </Alert>
          )}
          <Alert severity="info">
            {t(
              "Anlagenzuordnung, Gerätezugänge und Überwachungseinstellungen werden durch die Bearbeitung nicht verändert.",
            )}
          </Alert>
          {base?.archived_at && (
            <Alert severity="info">
              {t("Gerät archiviert")} · {stamp(base.archived_at)}
            </Alert>
          )}
          <Tabs
            value={tab}
            onChange={(_, value) => setTab(value)}
            variant="scrollable"
            scrollButtons="auto"
          >
            <Tab label={t("Gerätedaten")} />
            <Tab label={t("Zuordnung & Überwachung")} />
            <Tab label={t("Änderungshistorie")} />
          </Tabs>
          {draft &&
            tab === 0 &&
            (Object.keys(fields) as Field[]).map((key) => (
              <TextField
                key={key}
                label={t(fields[key])}
                disabled={busy}
                value={draft[key]}
                required={key === "name"}
                multiline={key === "notes"}
                minRows={key === "notes" ? 3 : undefined}
                inputProps={{
                  maxLength:
                    key === "notes"
                      ? 10000
                      : key === "installation_location"
                        ? 500
                        : 160,
                }}
                onChange={(e) => {
                  setDraft({ ...draft, [key]: e.target.value });
                  setDirty(true);
                }}
              />
            ))}
          {base && tab === 1 && (
            <Stack spacing={1} sx={{ overflowWrap: "anywhere" }}>
              {[
                ["Anlage", asset?.name || "–"],
                ["Gerätetyp", base.kind.toUpperCase()],
                ["P100-Kennung", base.p100_id || "–"],
                ["SIP-Endpunkt", base.sip_endpoint || "–"],
                [
                  "Kontrollrufüberwachung",
                  t(base.check_calls_enabled ? "Aktiviert" : "Deaktiviert"),
                ],
                ["Kontrollrufintervall (Minuten)", base.check_interval_minutes],
                ["Karenzzeit (Minuten)", base.check_grace_minutes],
                ["Kontrollruf fällig", stamp(base.check_due_at)],
                ["Letzter Kontrollruf", stamp(base.last_check)],
                [
                  "Auswertungsquelle",
                  t(base.analytics_primary ? "Ja" : "Nein"),
                ],
              ].map(([label, value]) => (
                <Box key={String(label)}>
                  <Typography variant="caption" color="text.secondary">
                    {t(String(label))}
                  </Typography>
                  <Typography variant="body2">{value ?? "–"}</Typography>
                </Box>
              ))}
            </Stack>
          )}
          {tab === 2 && (
            <>
              {history.isPending && <LinearProgress />}
              {history.isError && (
                <Alert severity="error">{failure(history.error)}</Alert>
              )}
              <Typography variant="caption">
                {t("Die letzten 50 Änderungen werden angezeigt.")}
              </Typography>
              {history.data?.map((row, index) => (
                <Box key={index} sx={{ overflowWrap: "anywhere" }}>
                  <Typography fontWeight={600}>
                    {t(actions[row.action] || row.action)} · {stamp(row.at)}
                  </Typography>
                  <Typography variant="body2">{row.subject}</Typography>
                  {row.detail.fields && (
                    <Typography variant="body2">
                      {row.detail.fields
                        .map((key) => t(fields[key as Field] || key))
                        .join(", ")}
                    </Typography>
                  )}
                  {row.detail.reason && (
                    <Typography sx={{ whiteSpace: "pre-wrap" }}>
                      {row.detail.reason}
                    </Typography>
                  )}
                </Box>
              ))}
            </>
          )}
          {error && <Alert severity="error">{error}</Alert>}
          {conflict && (
            <Button disabled={busy} onClick={reload}>
              {t("Aktuellen Stand laden")}
            </Button>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button disabled={busy} onClick={close}>
          {t("Abbrechen")}
        </Button>
        <Button
          disabled={!draft?.name.trim() || !base?.can_edit || busy || conflict}
          onClick={save}
        >
          {t("Speichern")}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
