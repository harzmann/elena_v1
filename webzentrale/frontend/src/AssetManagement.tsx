// Copyright (c) 2026 Jörg Harzmann. Revisioned asset editing and recoverable administrative archive.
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
import { api, post, type Asset } from "./api";
import { getLocale, t } from "./i18n";

const preservation =
  "Gerätezuordnungen, historische Daten sowie Kontrollruf- und Notrufüberwachung bleiben erhalten. Die Archivierung ändert nur den Verwaltungsstatus.";
const stamp = (value?: string | null) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";
const actions: Record<string, string> = {
  "asset.created": "Anlage angelegt",
  "asset.updated": "Anlagendaten geändert",
  "asset.archived": "Anlage archiviert",
  "asset.restored": "Anlage wiederhergestellt",
};
const names: Record<string, string> = {
  name: "Anlagenname",
  building: "Gebäude",
  address: "Adresse",
  latitude: "Breitengrad",
  longitude: "Längengrad",
  commissioned_year: "Baujahr",
  rated_load_kg: "Nennlast (kg)",
  floors: "Haltestellen",
  contacts: "Ansprechpartner",
  rescue_instructions: "Befreiungsanweisung",
};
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
                  : t(names[key] || key),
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
    /* String API errors use the language catalogue. */
  }
  return t(message);
}
type History = {
  at: string;
  subject: string;
  action: string;
  detail: { fields?: string[]; reason?: string };
};

export function AssetManagement({ asset }: { asset: Asset }) {
  const qc = useQueryClient();
  const [edit, setEdit] = useState(false),
    [operation, setOperation] = useState<{
      restore: boolean;
      revision: number;
    }>(),
    [reason, setReason] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [conflict, setConflict] = useState(false);
  async function archive() {
    setBusy(true);
    setError("");
    try {
      await post(
        `/assets/${asset.id}/${operation!.restore ? "restore" : "archive"}`,
        { revision: operation!.revision, reason },
      );
      await qc.invalidateQueries({ queryKey: ["assets"] });
      await qc.invalidateQueries({ queryKey: ["asset-detail", asset.id] });
      await qc.invalidateQueries({ queryKey: ["asset-history", asset.id] });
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
  return (
    <Stack spacing={1} mt={2}>
      {asset.archived_at && (
        <Alert severity="info">
          <Chip label={t("Archiviert")} size="small" sx={{ mr: 1 }} />
          {stamp(asset.archived_at)}
          {asset.archive_reason && (
            <Typography
              sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
            >
              {asset.archive_reason}
            </Typography>
          )}
          <Typography variant="body2">{t(preservation)}</Typography>
        </Alert>
      )}
      {(asset.can_edit || asset.can_archive) && (
        <Stack direction="row" flexWrap="wrap" gap={1}>
          {asset.can_edit && (
            <Button variant="outlined" onClick={() => setEdit(true)}>
              {t("Anlage bearbeiten")}
            </Button>
          )}
          {asset.can_archive && (
            <Button
              onClick={() => {
                setOperation({
                  restore: !!asset.archived_at,
                  revision: asset.revision!,
                });
                setReason("");
                setError("");
                setConflict(false);
              }}
            >
              {t(asset.archived_at ? "Wiederherstellen" : "Archivieren")}
            </Button>
          )}
        </Stack>
      )}
      {edit && (
        <AssetEditor identity={asset.id} onClose={() => setEdit(false)} />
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
            operation?.restore
              ? "Anlage wiederherstellen"
              : "Anlage archivieren",
          )}
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2} pt={1}>
            <Typography fontWeight={600}>{asset.name}</Typography>
            <Alert severity="info">{t(preservation)}</Alert>
            <TextField
              label={t("Begründung")}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              multiline
              minRows={2}
              required
              inputProps={{ maxLength: 2000 }}
            />
            {error && <Alert severity="error">{error}</Alert>}
            {conflict && (
              <Button
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    const current = await api<Asset>(`/assets/${asset.id}`);
                    qc.setQueryData<Asset[]>(["assets"], (rows) =>
                      rows?.map((row) =>
                        row.id === current.id ? current : row,
                      ),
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
                }}
              >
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

interface Draft {
  name: string;
  building: string;
  address: string;
  latitude: string;
  longitude: string;
  commissioned_year: string;
  rated_load_kg: string;
  rescue_instructions: string;
  floors: { key: string; code: string; label: string }[];
  contacts: { key: string; values: Record<string, string> }[];
}
const draftOf = (row: Asset): Draft => ({
  name: row.name,
  building: row.building,
  address: row.address,
  latitude: row.latitude?.toString() || "",
  longitude: row.longitude?.toString() || "",
  commissioned_year: row.commissioned_year?.toString() || "",
  rated_load_kg: row.rated_load_kg?.toString() || "",
  rescue_instructions: row.rescue_instructions || "",
  floors: Object.entries(row.floors).map(([code, label]) => ({
    key: crypto.randomUUID(),
    code,
    label,
  })),
  contacts: (row.contacts || []).map((values) => ({
    key: crypto.randomUUID(),
    values: { ...values },
  })),
});

function AssetEditor({
  identity,
  onClose,
}: {
  identity: string;
  onClose: () => void;
}) {
  const qc = useQueryClient(),
    [draft, setDraft] = useState<Draft>(),
    [base, setBase] = useState<Asset>(),
    [tab, setTab] = useState(0),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [conflict, setConflict] = useState(false),
    [dirty, setDirty] = useState(false);
  const detail = useQuery({
    queryKey: ["asset-detail", identity],
    queryFn: () => api<Asset>(`/assets/${identity}`),
    refetchOnWindowFocus: false,
    staleTime: 0,
  });
  const history = useQuery({
    queryKey: ["asset-history", identity],
    queryFn: () => api<History[]>(`/assets/${identity}/history`),
    enabled: tab === 2,
    refetchOnWindowFocus: false,
  });
  useEffect(() => {
    if (detail.data && !detail.isFetching && !base) {
      setBase(detail.data);
      setDraft(draftOf(detail.data));
    }
  }, [detail.data, detail.isFetching, base]);
  const change = (values: Partial<Draft>) => {
    setDraft((current) => ({ ...current!, ...values }));
    setDirty(true);
  };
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
      const current = await detail.refetch();
      if (current.error) throw current.error;
      if (current.data) {
        qc.setQueryData<Asset[]>(["assets"], (rows) =>
          rows?.map((row) =>
            row.id === current.data!.id ? current.data! : row,
          ),
        );
        setBase(current.data);
        setDraft(draftOf(current.data));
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
    if (!draft || !base) return;
    setError("");
    const codes = draft.floors.map((f) => f.code);
    if (
      codes.some((code) => !code.trim()) ||
      new Set(codes).size !== codes.length
    ) {
      setError(
        t("Haltestellenkennungen müssen ausgefüllt und eindeutig sein."),
      );
      return;
    }
    const numeric = (
      key: "latitude" | "longitude" | "commissioned_year" | "rated_load_kg",
    ) => (draft[key].trim() === "" ? null : Number(draft[key]));
    const numbers = {
      latitude: numeric("latitude"),
      longitude: numeric("longitude"),
      commissioned_year: numeric("commissioned_year"),
      rated_load_kg: numeric("rated_load_kg"),
    };
    if (
      Object.values(numbers).some(
        (value) => value !== null && !Number.isFinite(value),
      )
    ) {
      setError(t("Bitte gültige Zahlen eingeben."));
      return;
    }
    setBusy(true);
    try {
      await api(`/assets/${identity}`, {
        method: "PATCH",
        body: JSON.stringify({
          revision: base.revision,
          customer_id: base.customer_id,
          name: draft.name,
          building: draft.building,
          address: draft.address,
          ...numbers,
          floors: Object.fromEntries(
            draft.floors.map((f) => [f.code, f.label]),
          ),
          ...(base.can_edit_rescue
            ? {
                rescue_instructions: draft.rescue_instructions,
                contacts: draft.contacts.map((c) => c.values),
              }
            : {}),
        }),
      });
      await qc.invalidateQueries({ queryKey: ["assets"] });
      await qc.invalidateQueries({ queryKey: ["asset-detail", identity] });
      await qc.invalidateQueries({ queryKey: ["asset-history", identity] });
      onClose();
    } catch (e) {
      setError(failure(e));
      setConflict((e as Error).message.includes("zwischenzeitlich"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog open onClose={close} fullWidth maxWidth="md">
      <DialogTitle>{t("Anlage bearbeiten")}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} pt={1}>
          {detail.isFetching && <LinearProgress />}
          {detail.isError && (
            <Alert severity="error">
              {failure(detail.error)}
              <Button onClick={reload}>{t("Erneut versuchen")}</Button>
            </Alert>
          )}
          {base?.archived_at && (
            <Alert severity="info">
              {t("Archiviert")} · {stamp(base.archived_at)}
            </Alert>
          )}
          <Alert severity="info">
            {t(
              "Kundenzuordnung und Gerätezuordnungen werden durch die Bearbeitung nicht verändert.",
            )}
          </Alert>
          <Tabs
            value={tab}
            onChange={(_, value) => setTab(value)}
            variant="scrollable"
            scrollButtons="auto"
          >
            <Tab label={t("Anlagendaten")} />
            {
              <Tab
                label={t("Befreiung & Ansprechpartner")}
                disabled={!base?.can_edit_rescue}
              />
            }
            <Tab label={t("Änderungshistorie")} />
          </Tabs>
          {draft && tab === 0 && (
            <>
              <TextField
                label={t("Anlagenname")}
                required
                value={draft.name}
                onChange={(e) => change({ name: e.target.value })}
                inputProps={{ maxLength: 160 }}
              />
              <TextField
                label={t("Gebäude")}
                value={draft.building}
                onChange={(e) => change({ building: e.target.value })}
                inputProps={{ maxLength: 160 }}
              />
              <TextField
                label={t("Adresse")}
                value={draft.address}
                onChange={(e) => change({ address: e.target.value })}
                inputProps={{ maxLength: 500 }}
              />
              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
                  gap: 2,
                }}
              >
                {(
                  [
                    "latitude",
                    "longitude",
                    "commissioned_year",
                    "rated_load_kg",
                  ] as const
                ).map((key) => (
                  <TextField
                    key={key}
                    type="number"
                    label={t(names[key])}
                    value={draft[key]}
                    onChange={(e) => change({ [key]: e.target.value })}
                    inputProps={{
                      step:
                        key === "latitude" || key === "longitude" ? "any" : 1,
                    }}
                  />
                ))}
              </Box>
              <Typography variant="h6">{t("Haltestellen")}</Typography>
              {draft.floors.map((floor, index) => (
                <Stack
                  key={floor.key}
                  spacing={1}
                  direction={{ xs: "column", sm: "row" }}
                >
                  <TextField
                    label={t("Haltestellenkennung")}
                    value={floor.code}
                    onChange={(e) =>
                      change({
                        floors: draft.floors.map((f, i) =>
                          i === index ? { ...f, code: e.target.value } : f,
                        ),
                      })
                    }
                  />
                  <TextField
                    label={t("Bezeichnung")}
                    value={floor.label}
                    onChange={(e) =>
                      change({
                        floors: draft.floors.map((f, i) =>
                          i === index ? { ...f, label: e.target.value } : f,
                        ),
                      })
                    }
                  />
                  <Button
                    onClick={() =>
                      change({
                        floors: draft.floors.filter((_, i) => i !== index),
                      })
                    }
                  >
                    {t("Haltestelle entfernen")}
                  </Button>
                </Stack>
              ))}
              <Button
                disabled={draft.floors.length >= 100}
                onClick={() =>
                  change({
                    floors: [
                      ...draft.floors,
                      { key: crypto.randomUUID(), code: "", label: "" },
                    ],
                  })
                }
              >
                {t("Haltestelle hinzufügen")}
              </Button>
            </>
          )}
          {draft && tab === 1 && base?.can_edit_rescue && (
            <>
              <TextField
                label={t("Befreiungsanweisung")}
                value={draft.rescue_instructions}
                multiline
                minRows={4}
                inputProps={{ maxLength: 10000 }}
                onChange={(e) =>
                  change({ rescue_instructions: e.target.value })
                }
              />
              {draft.contacts.map((contact, index) => (
                <Stack
                  key={contact.key}
                  spacing={1}
                  sx={{
                    border: "1px solid",
                    borderColor: "divider",
                    borderRadius: 1,
                    p: 2,
                  }}
                >
                  {[
                    ["name", "Name des Ansprechpartners"],
                    ["phone", "Telefon"],
                    ["email", "E-Mail"],
                    ["role", "Funktion"],
                  ].map(([key, label]) => (
                    <TextField
                      key={key}
                      label={t(label)}
                      value={contact.values[key] || ""}
                      onChange={(e) =>
                        change({
                          contacts: draft.contacts.map((c, i) =>
                            i === index
                              ? {
                                  ...c,
                                  values: {
                                    ...c.values,
                                    [key]: e.target.value,
                                  },
                                }
                              : c,
                          ),
                        })
                      }
                    />
                  ))}
                  <Button
                    onClick={() =>
                      change({
                        contacts: draft.contacts.filter((_, i) => i !== index),
                      })
                    }
                  >
                    {t("Ansprechpartner entfernen")}
                  </Button>
                </Stack>
              ))}
              <Button
                disabled={draft.contacts.length >= 20}
                onClick={() =>
                  change({
                    contacts: [
                      ...draft.contacts,
                      {
                        key: crypto.randomUUID(),
                        values: { name: "", phone: "", email: "", role: "" },
                      },
                    ],
                  })
                }
              >
                {t("Ansprechpartner hinzufügen")}
              </Button>
            </>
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
                        .map((key) => t(names[key] || key))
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
          disabled={
            !draft || !base?.can_edit || busy || conflict || !draft.name.trim()
          }
          onClick={save}
        >
          {t("Speichern")}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
