// Copyright (c) 2026 Jörg Harzmann. Customer master data, recoverable archive and documented communication.
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Box,
  Button,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControlLabel,
  LinearProgress,
  MenuItem,
  Paper,
  Snackbar,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import {
  api,
  post,
  type Asset,
  type Customer,
  type CustomerAddress,
  type CustomerContact,
} from "./api";
import { getLocale, t } from "./i18n";

const address = (): CustomerAddress => ({
  street: "",
  additional: "",
  postal_code: "",
  city: "",
  country: "Deutschland",
});
const stamp = (value?: string | null) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        timeZone: "Europe/Berlin",
        dateStyle: "short",
        timeStyle: "short",
      }).format(new Date(value))
    : "–";
const fields: Record<string, string> = {
  name: "Name / Firma",
  customer_number: "Kundennummer",
  contact: "Kontaktvermerk",
  address: "Anschrift",
  billing_address: "Rechnungsadresse",
  phone: "Telefon",
  email: "E-Mail",
  website: "Webseite",
  vat_id: "USt-IdNr.",
  contacts: "Ansprechpartner",
  notes: "Interne Hinweise",
};
interface Draft {
  name: string;
  customer_number: string | null;
  contact: string;
  address: CustomerAddress;
  billing_address: CustomerAddress | null;
  phone: string;
  email: string;
  website: string;
  vat_id: string;
  contacts: CustomerContact[];
  notes: string;
}
const draftOf = (row?: Customer): Draft => ({
  name: row?.name || "",
  customer_number: row?.customer_number || null,
  contact: row?.contact || "",
  address: { ...address(), ...row?.address },
  billing_address: row?.billing_address
    ? { ...address(), ...row.billing_address }
    : null,
  phone: row?.phone || "",
  email: row?.email || "",
  website: row?.website || "",
  vat_id: row?.vat_id || "",
  contacts: row?.contacts || [],
  notes: row?.notes || "",
});
const channelNames: Record<string, string> = {
  phone: "Telefonat",
  email: "E-Mail",
  meeting: "Besprechung",
  note: "Notiz",
  other: "Sonstiges",
};
const directions: Record<string, string> = {
  inbound: "Eingehend",
  outbound: "Ausgehend",
  internal: "Intern",
};
const actions: Record<string, string> = {
  "customer.created": "Kunde angelegt",
  "customer.updated": "Stammdaten geändert",
  "customer.archived": "Kunde archiviert",
  "customer.restored": "Kunde wiederhergestellt",
  "customer.communication_added": "Kommunikation dokumentiert",
};
function failureText(error: unknown) {
  const message = (error as Error).message;
  try {
    const issues = JSON.parse(message);
    if (Array.isArray(issues))
      return issues
        .map((issue) => {
          const location = (issue.loc || [])
            .filter((key: unknown) => key !== "body")
            .map((key: string | number) =>
              typeof key === "number" ? String(key + 1) : t(fields[key] || key),
            )
            .join(" · ");
          return (
            location +
            ": " +
            t(
              String(issue.msg || "Ungültige Eingabe").replace(
                /^Value error, /,
                "",
              ),
            )
          );
        })
        .join("; ");
  } catch {
    /* API string errors are already suitable for the language catalogue. */
  }
  return t(message);
}

export default function Customers({
  customers,
  assets,
  customerId,
  search,
  maxCustomers,
  canCreate,
  onAssets,
}: {
  customers: Customer[];
  assets: Asset[];
  customerId: string;
  search: string;
  maxCustomers: number;
  canCreate: boolean;
  onAssets: (id: string) => void;
}) {
  const cache = useQueryClient();
  const [status, setStatus] = useState("active"),
    [edit, setEdit] = useState<Customer | null | undefined>(),
    [archive, setArchive] = useState<{ row: Customer; restore: boolean }>(),
    [reason, setReason] = useState(""),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [success, setSuccess] = useState("");
  useEffect(() => {
    const row = customers.find((c) => c.id === customerId);
    if (row?.archived_at) setStatus("all");
  }, [customerId]);
  const visible = customers.filter(
    (c) =>
      (!customerId || c.id === customerId) &&
      (status === "all" ||
        (status === "archived" ? !!c.archived_at : !c.archived_at)) &&
      [
        c.name,
        c.customer_number,
        c.contact,
        c.address?.city,
        c.address?.postal_code,
        c.email,
        c.phone,
      ]
        .join(" ")
        .toLocaleLowerCase()
        .includes(search.toLocaleLowerCase()),
  );
  async function refresh() {
    await cache.invalidateQueries({ queryKey: ["customers"] });
  }
  async function changeArchive() {
    if (!archive) return;
    setBusy(true);
    setError("");
    try {
      await post(
        `/customers/${archive.row.id}/${archive.restore ? "restore" : "archive"}`,
        { revision: archive.row.revision, reason },
      );
      setArchive(undefined);
      await refresh();
      setSuccess(
        archive.restore ? "Kunde wiederhergestellt" : "Kunde archiviert",
      );
    } catch (e) {
      setError(failureText(e));
      await refresh();
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Stack
        direction={{ xs: "column", sm: "row" }}
        justifyContent="space-between"
        gap={2}
        mb={2}
      >
        <Box>
          <Typography variant="body2">
            {t("{0} Kunden insgesamt · {1} archiviert", {
              0: customers.length,
              1: customers.filter((c) => c.archived_at).length,
            })}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {t(
              "Pilotgrenze: {0} Kunden einschließlich archivierter Datensätze",
              { 0: maxCustomers },
            )}
          </Typography>
        </Box>
        <Stack direction="row" flexWrap="wrap" gap={1}>
          <TextField
            select
            size="small"
            label={t("Kundenstatus")}
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            sx={{ minWidth: 170 }}
          >
            <MenuItem value="active">{t("Aktive Kunden")}</MenuItem>
            <MenuItem value="archived">{t("Archivierte Kunden")}</MenuItem>
            <MenuItem value="all">{t("Alle Kunden")}</MenuItem>
          </TextField>
          {canCreate && (
            <Button
              variant="contained"
              disabled={customers.length >= maxCustomers}
              onClick={() => setEdit(null)}
            >
              {t("Kunde hinzufügen")}
            </Button>
          )}
        </Stack>
      </Stack>
      <Box className="customer-grid">
        {visible.map((c) => (
          <Paper key={c.id} variant="outlined" sx={{ p: 2.5, minWidth: 0 }}>
            <Stack direction="row" justifyContent="space-between" gap={1}>
              <Typography variant="h6">{c.name}</Typography>
              {c.archived_at && <Chip size="small" label={t("Archiviert")} />}
            </Stack>
            {c.customer_number && (
              <Typography variant="caption">
                {t("Kundennummer")}: {c.customer_number}
              </Typography>
            )}
            <Typography variant="body2" mt={2}>
              {[
                c.address?.street,
                c.address?.additional,
                [c.address?.postal_code, c.address?.city]
                  .filter(Boolean)
                  .join(" "),
                c.address?.country,
              ]
                .filter(Boolean)
                .join(" · ") || t("Keine Anschrift hinterlegt")}
            </Typography>
            <Typography
              variant="body2"
              color="text.secondary"
              mt={1}
              sx={{ overflowWrap: "anywhere" }}
            >
              {[c.phone, c.email].filter(Boolean).join(" · ") ||
                c.contact ||
                t("Keine Kontaktdaten hinterlegt")}
            </Typography>
            <Chip
              size="small"
              sx={{ mt: 2 }}
              label={t("{0} Anlagen", {
                0: assets.filter((a) => a.customer_id === c.id).length,
              })}
            />
            <Stack direction="row" flexWrap="wrap" gap={1} mt={2}>
              <Button onClick={() => setEdit(c)}>
                {t(c.can_edit ? "Bearbeiten" : "Stammdaten anzeigen")}
              </Button>
              <Button onClick={() => onAssets(c.id)}>
                {t("Anlagen anzeigen")}
              </Button>
              {c.can_archive && (
                <Button
                  onClick={() => {
                    setReason("");
                    setError("");
                    setArchive({ row: c, restore: !!c.archived_at });
                  }}
                >
                  {t(c.archived_at ? "Wiederherstellen" : "Archivieren")}
                </Button>
              )}
            </Stack>
          </Paper>
        ))}
      </Box>
      {!visible.length && (
        <Alert severity="info">{t("Keine Kunden für diesen Filter.")}</Alert>
      )}
      {edit !== undefined && (
        <CustomerDialog
          identity={edit?.id}
          onClose={() => setEdit(undefined)}
          onSaved={async () => {
            setEdit(undefined);
            await refresh();
            setSuccess("Kundenstammdaten gespeichert");
          }}
        />
      )}
      <Dialog
        open={!!archive}
        onClose={busy ? undefined : () => setArchive(undefined)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>
          {t(
            archive?.restore ? "Kunden wiederherstellen" : "Kunden archivieren",
          )}
        </DialogTitle>
        <DialogContent dividers>
          <Typography variant="h6" mb={2}>
            {archive?.row.name}
          </Typography>
          <Alert severity="info">
            {t(
              "Die Archivierung betrifft die Kundenverwaltung. Bestehende Anlagen, Geräte, Zugriffsrechte und die Notrufüberwachung bleiben aktiv.",
            )}
          </Alert>
          <TextField
            fullWidth
            multiline
            minRows={2}
            required
            label={t("Begründung")}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            sx={{ mt: 2 }}
            slotProps={{ htmlInput: { maxLength: 2000 } }}
          />
          {error && (
            <Alert severity="error" sx={{ mt: 2 }}>
              {t(error)}
              <Button
                onClick={async () => {
                  if (archive) {
                    try {
                      const row = await api<Customer>(
                        `/customers/${archive.row.id}`,
                      );
                      setArchive({ ...archive, row });
                      setError("");
                    } catch (e) {
                      setError((e as Error).message);
                    }
                  }
                }}
              >
                {t("Aktuellen Stand laden")}
              </Button>
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button disabled={busy} onClick={() => setArchive(undefined)}>
            {t("Abbrechen")}
          </Button>
          <Button
            disabled={busy || !reason.trim()}
            variant="contained"
            onClick={() => void changeArchive()}
          >
            {t(archive?.restore ? "Wiederherstellen" : "Archivieren")}
          </Button>
        </DialogActions>
      </Dialog>
      {!archive && error && (
        <Alert severity="error" sx={{ mt: 2 }}>
          {t(error)}
        </Alert>
      )}
      <Snackbar
        open={!!success}
        autoHideDuration={4500}
        onClose={() => setSuccess("")}
        message={t(success)}
      />
    </>
  );
}

function CustomerDialog({
  identity,
  onClose,
  onSaved,
}: {
  identity?: string;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const cache = useQueryClient(),
    [tab, setTab] = useState("master"),
    [draft, setDraft] = useState<Draft>(draftOf()),
    [baseline, setBaseline] = useState(""),
    [revision, setRevision] = useState(1),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [conflict, setConflict] = useState(false);
  const initialized = useRef(false);
  const query = useQuery({
    queryKey: ["customer", identity],
    queryFn: () => api<Customer>(`/customers/${identity}`),
    enabled: !!identity,
    refetchOnWindowFocus: false,
    staleTime: 0,
  });
  function load(row?: Customer) {
    const next = draftOf(row);
    setDraft(next);
    setBaseline(JSON.stringify(next));
    setRevision(row?.revision || 1);
    setConflict(false);
    setError("");
  }
  useEffect(() => {
    if (
      !initialized.current &&
      (!identity || (query.data && !query.isFetching))
    ) {
      initialized.current = true;
      load(query.data);
    }
  }, [identity, query.data, query.isFetching]);
  const row = query.data,
    editable = !identity || !!row?.can_edit,
    internal = !identity || !!row?.can_view_internal,
    dirty = JSON.stringify(draft) !== baseline;
  async function save() {
    setBusy(true);
    setError("");
    try {
      if (identity)
        await api(`/customers/${identity}`, {
          method: "PATCH",
          body: JSON.stringify({ ...draft, revision }),
        });
      else await post("/customers", draft);
      await cache.invalidateQueries({ queryKey: ["customer", identity] });
      await onSaved();
    } catch (e) {
      const message = (e as Error).message;
      setError(failureText(e));
      if (
        message ===
        "Kunde wurde zwischenzeitlich geändert; aktuellen Stand laden"
      )
        setConflict(true);
    } finally {
      setBusy(false);
    }
  }
  function field(
    key: keyof Draft,
    label: string,
    type = "text",
    multiline = false,
  ) {
    return (
      <TextField
        key={key}
        fullWidth
        type={type}
        multiline={multiline}
        minRows={multiline ? 3 : undefined}
        label={t(label)}
        required={key === "name"}
        value={draft[key] || ""}
        onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}
        disabled={!editable || busy}
      />
    );
  }
  return (
    <Dialog open onClose={busy ? undefined : onClose} fullWidth maxWidth="md">
      <DialogTitle>
        {t(
          identity
            ? editable
              ? "Kunden bearbeiten"
              : "Kundenstammdaten"
            : "Kunde hinzufügen",
        )}
      </DialogTitle>
      <DialogContent dividers>
        {query.isFetching && !query.data && <LinearProgress />}
        {query.error && (
          <Alert severity="error">{t(query.error.message)}</Alert>
        )}
        {row?.archived_at && (
          <Alert severity="info" sx={{ mb: 2 }}>
            {t("Archiviert")}: {stamp(row.archived_at)}
            {row.archive_reason && " · " + row.archive_reason}
          </Alert>
        )}
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {t(error)}
          </Alert>
        )}
        {conflict && (
          <Alert
            severity="warning"
            sx={{ mb: 2 }}
            action={
              <Button
                onClick={async () => {
                  const result = await query.refetch();
                  if (result.data) load(result.data);
                }}
              >
                {t("Aktuellen Stand laden")}
              </Button>
            }
          >
            {t(
              "Deine Eingaben bleiben erhalten. Neuladen verwirft die eigenen Änderungen.",
            )}
          </Alert>
        )}
        <Tabs
          value={tab}
          onChange={(_, value) => setTab(value)}
          variant="scrollable"
          allowScrollButtonsMobile
          sx={{ mb: 3 }}
        >
          <Tab value="master" label={t("Stammdaten")} />
          <Tab value="contacts" label={t("Ansprechpartner")} />
          {identity && internal && (
            <Tab value="communications" label={t("Kommunikation")} />
          )}
          {identity && internal && (
            <Tab value="history" label={t("Änderungshistorie")} />
          )}
        </Tabs>
        {tab === "master" && (
          <Stack gap={2}>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
                gap: 2,
              }}
            >
              {field("name", "Name / Firma")}
              {field("customer_number", "Kundennummer")}
              {field("phone", "Telefon")}
              {field("email", "E-Mail", "email")}
              {field("website", "Webseite", "url")}
              {internal && field("vat_id", "USt-IdNr.")}
            </Box>
            <AddressFields
              value={draft.address}
              onChange={(value) => setDraft({ ...draft, address: value })}
              disabled={!editable || busy}
              label="Anschrift"
            />
            {field("contact", "Kontaktvermerk")}
            {internal && (
              <>
                <FormControlLabel
                  control={
                    <Checkbox
                      disabled={!editable || busy}
                      checked={!!draft.billing_address}
                      onChange={(_, checked) =>
                        setDraft({
                          ...draft,
                          billing_address: checked
                            ? { ...draft.address }
                            : null,
                        })
                      }
                    />
                  }
                  label={t("Abweichende Rechnungsadresse")}
                />
                {draft.billing_address && (
                  <AddressFields
                    value={draft.billing_address}
                    onChange={(value) =>
                      setDraft({ ...draft, billing_address: value })
                    }
                    disabled={!editable || busy}
                    label="Rechnungsadresse"
                  />
                )}
                {field("notes", "Interne Hinweise", "text", true)}
              </>
            )}
          </Stack>
        )}
        {tab === "contacts" && (
          <Stack gap={2}>
            <Alert severity="info">
              {t(
                "Allgemeine Ansprechpartner des Kunden. Befreiungskontakte werden weiterhin pro Anlage gepflegt.",
              )}
            </Alert>
            {draft.contacts.map((contact, index) => (
              <Paper key={contact.id} variant="outlined" sx={{ p: 2 }}>
                <Stack direction="row" justifyContent="space-between">
                  <Typography variant="subtitle1">
                    {t("Ansprechpartner {0}", { 0: index + 1 })}
                  </Typography>
                  {editable && (
                    <Button
                      disabled={busy}
                      onClick={() =>
                        setDraft({
                          ...draft,
                          contacts: draft.contacts.filter(
                            (c) => c.id !== contact.id,
                          ),
                        })
                      }
                    >
                      {t("Ansprechpartner entfernen")}
                    </Button>
                  )}
                </Stack>
                <Box
                  sx={{
                    display: "grid",
                    gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
                    gap: 2,
                    my: 2,
                  }}
                >
                  {(
                    [
                      ["name", "Name des Ansprechpartners"],
                      ["position", "Funktion"],
                      ["department", "Abteilung"],
                      ["phone", "Telefon"],
                      ["mobile", "Mobil"],
                      ["email", "E-Mail"],
                      ["remark", "Kontakt-Hinweis"],
                    ] as const
                  ).map(([key, label]) => (
                    <TextField
                      fullWidth
                      key={key}
                      label={t(label)}
                      required={key === "name"}
                      disabled={!editable || busy}
                      value={contact[key]}
                      onChange={(e) =>
                        setDraft({
                          ...draft,
                          contacts: draft.contacts.map((c) =>
                            c.id === contact.id
                              ? { ...c, [key]: e.target.value }
                              : c,
                          ),
                        })
                      }
                    />
                  ))}
                  <TextField
                    select
                    label={t("Bevorzugter Kommunikationsweg")}
                    value={contact.preferred_channel}
                    disabled={!editable || busy}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        contacts: draft.contacts.map((c) =>
                          c.id === contact.id
                            ? {
                                ...c,
                                preferred_channel: e.target
                                  .value as CustomerContact["preferred_channel"],
                              }
                            : c,
                        ),
                      })
                    }
                  >
                    <MenuItem value="none">{t("Keine Präferenz")}</MenuItem>
                    <MenuItem value="phone">{t("Telefon")}</MenuItem>
                    <MenuItem value="email">{t("E-Mail")}</MenuItem>
                  </TextField>
                </Box>
                <FormControlLabel
                  control={
                    <Checkbox
                      disabled={!editable || busy}
                      checked={contact.primary}
                      onChange={(_, checked) =>
                        setDraft({
                          ...draft,
                          contacts: draft.contacts.map((c) => ({
                            ...c,
                            primary: c.id === contact.id ? checked : false,
                          })),
                        })
                      }
                    />
                  }
                  label={t("Hauptansprechpartner")}
                />
              </Paper>
            ))}
            {identity && row && row.contacts === undefined && !internal && (
              <Alert severity="info">
                {t(
                  "Für diese Freigabe sind keine allgemeinen Ansprechpartner verfügbar. Anlagenbezogene Kontakte stehen in der Anlagenkarte.",
                )}
              </Alert>
            )}
            {!draft.contacts.length &&
              (!identity || row?.contacts !== undefined) && (
                <Typography color="text.secondary">
                  {t("Keine Ansprechpartner hinterlegt")}
                </Typography>
              )}
            {editable && (
              <Button
                disabled={busy || draft.contacts.length >= 50}
                onClick={() =>
                  setDraft({
                    ...draft,
                    contacts: [
                      ...draft.contacts,
                      {
                        id: crypto.randomUUID(),
                        name: "",
                        position: "",
                        department: "",
                        phone: "",
                        mobile: "",
                        email: "",
                        preferred_channel: "none",
                        primary: draft.contacts.length === 0,
                        remark: "",
                      },
                    ],
                  })
                }
              >
                {t("Ansprechpartner hinzufügen")}
              </Button>
            )}
          </Stack>
        )}
        {tab === "communications" && identity && row && internal && (
          <Communications customer={row} />
        )}
        {tab === "history" && identity && internal && (
          <CustomerHistory identity={identity} />
        )}
      </DialogContent>
      <DialogActions>
        <Button disabled={busy} onClick={onClose}>
          {t(editable ? "Abbrechen" : "Schließen")}
        </Button>
        {editable && (
          <Button
            variant="contained"
            disabled={
              busy ||
              !draft.name.trim() ||
              !!query.error ||
              conflict ||
              !dirty ||
              (!!identity && !query.data) ||
              draft.contacts.some((c) => !c.name.trim())
            }
            onClick={() => void save()}
          >
            {t("Speichern")}
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
}

function AddressFields({
  value,
  onChange,
  disabled,
  label,
}: {
  value: CustomerAddress;
  onChange: (value: CustomerAddress) => void;
  disabled: boolean;
  label: string;
}) {
  return (
    <Box>
      <Typography variant="subtitle1" mb={2}>
        {t(label)}
      </Typography>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
          gap: 2,
        }}
      >
        {(
          [
            ["street", "Straße und Hausnummer"],
            ["additional", "Adresszusatz"],
            ["postal_code", "Postleitzahl"],
            ["city", "Ort"],
            ["country", "Land"],
          ] as const
        ).map(([key, name]) => (
          <TextField
            fullWidth
            key={key}
            label={t(label) + " · " + t(name)}
            value={value[key]}
            disabled={disabled}
            onChange={(e) => onChange({ ...value, [key]: e.target.value })}
          />
        ))}
      </Box>
    </Box>
  );
}

interface Communication {
  id: string;
  channel: string;
  direction: string;
  subject: string;
  body: string;
  contact_name: string;
  occurred_at: string;
  author_name: string;
  created_at: string;
}
function Communications({ customer }: { customer: Customer }) {
  const cache = useQueryClient(),
    [cursor, setCursor] = useState<string[]>([]),
    [open, setOpen] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    channel: "note",
    direction: "internal",
    subject: "",
    body: "",
    contact_id: "",
    occurred_at: "",
  });
  const current = cursor.at(-1),
    query = useQuery({
      queryKey: ["customer-communications", customer.id, current],
      queryFn: () =>
        api<{ items: Communication[]; next_cursor: string | null }>(
          `/customers/${customer.id}/communications${current ? "?cursor=" + encodeURIComponent(current) : ""}`,
        ),
    });
  async function save() {
    setBusy(true);
    setError("");
    try {
      await post(`/customers/${customer.id}/communications`, {
        ...form,
        contact_id: form.contact_id || null,
        occurred_at: form.occurred_at
          ? new Date(form.occurred_at).toISOString()
          : null,
      });
      setOpen(false);
      setCursor([]);
      await cache.invalidateQueries({
        queryKey: ["customer-communications", customer.id],
      });
      await cache.invalidateQueries({
        queryKey: ["customer-history", customer.id],
      });
    } catch (e) {
      setError(failureText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Stack
        direction={{ xs: "column", sm: "row" }}
        justifyContent="space-between"
        gap={1}
      >
        <Typography variant="subtitle1">
          {t("Zuletzt erfasste Kommunikation")}
        </Typography>
        <Button
          variant="outlined"
          onClick={() => {
            setForm({
              channel: "note",
              direction: "internal",
              subject: "",
              body: "",
              contact_id: "",
              occurred_at: "",
            });
            setError("");
            setOpen(true);
          }}
        >
          {t("Kommunikation dokumentieren")}
        </Button>
      </Stack>
      {query.isFetching && <LinearProgress />}
      {query.error && <Alert severity="error">{t(query.error.message)}</Alert>}
      {query.data?.items.map((item) => (
        <Box key={item.id} sx={{ py: 2, borderBottom: "1px solid #e4eaed" }}>
          <Typography variant="subtitle2">{item.subject}</Typography>
          <Typography variant="caption" color="text.secondary">
            {stamp(item.occurred_at)} · {t(channelNames[item.channel])} ·{" "}
            {t(directions[item.direction])} ·{" "}
            {item.contact_name || item.author_name}
          </Typography>
          <Typography
            sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", mt: 1 }}
            variant="body2"
          >
            {item.body}
          </Typography>
        </Box>
      ))}
      {!query.isFetching && !query.data?.items.length && (
        <Typography color="text.secondary" my={2}>
          {t("Noch keine Kommunikation dokumentiert")}
        </Typography>
      )}
      <Stack direction="row" gap={1} mt={2}>
        <Button
          disabled={!cursor.length}
          onClick={() => setCursor(cursor.slice(0, -1))}
        >
          {t("Neuere Einträge")}
        </Button>
        <Button
          disabled={!query.data?.next_cursor}
          onClick={() => setCursor([...cursor, query.data!.next_cursor!])}
        >
          {t("Ältere Einträge")}
        </Button>
      </Stack>
      <Dialog
        open={open}
        onClose={busy ? undefined : () => setOpen(false)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>{t("Kommunikation dokumentieren")}</DialogTitle>
        <DialogContent dividers>
          <Stack gap={2}>
            <TextField
              select
              label={t("Kanal")}
              value={form.channel}
              onChange={(e) => setForm({ ...form, channel: e.target.value })}
            >
              {Object.entries(channelNames).map(([key, name]) => (
                <MenuItem key={key} value={key}>
                  {t(name)}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              label={t("Richtung")}
              value={form.direction}
              onChange={(e) => setForm({ ...form, direction: e.target.value })}
            >
              {Object.entries(directions).map(([key, name]) => (
                <MenuItem key={key} value={key}>
                  {t(name)}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label={t("Betreff")}
              required
              value={form.subject}
              onChange={(e) => setForm({ ...form, subject: e.target.value })}
              slotProps={{ htmlInput: { maxLength: 200 } }}
            />
            <TextField
              label={t("Inhalt / Gesprächsnotiz")}
              required
              multiline
              minRows={4}
              value={form.body}
              onChange={(e) => setForm({ ...form, body: e.target.value })}
              slotProps={{ htmlInput: { maxLength: 10000 } }}
            />
            <TextField
              select
              label={t("Ansprechpartner (gespeichert)")}
              value={form.contact_id}
              onChange={(e) => setForm({ ...form, contact_id: e.target.value })}
            >
              <MenuItem value="">{t("Ohne Zuordnung")}</MenuItem>
              {customer.contacts?.map((c) => (
                <MenuItem key={c.id} value={c.id}>
                  {c.name}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label={t("Zeitpunkt (optional)")}
              type="datetime-local"
              value={form.occurred_at}
              onChange={(e) =>
                setForm({ ...form, occurred_at: e.target.value })
              }
              slotProps={{ inputLabel: { shrink: true } }}
              helperText={t(
                "Leer: aktueller Zeitpunkt. Eingabe in Zeitzone {0}.",
                { 0: Intl.DateTimeFormat().resolvedOptions().timeZone },
              )}
            />
            {error && <Alert severity="error">{t(error)}</Alert>}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button disabled={busy} onClick={() => setOpen(false)}>
            {t("Abbrechen")}
          </Button>
          <Button
            variant="contained"
            disabled={busy || !form.subject.trim() || !form.body.trim()}
            onClick={() => void save()}
          >
            {t("Eintrag speichern")}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

function CustomerHistory({ identity }: { identity: string }) {
  const query = useQuery({
    queryKey: ["customer-history", identity],
    queryFn: () =>
      api<
        {
          at: string;
          subject: string;
          action: string;
          detail: { fields?: string[]; reason?: string };
        }[]
      >(`/customers/${identity}/history`),
  });
  return (
    <>
      {query.isFetching && <LinearProgress />}
      {query.error && <Alert severity="error">{t(query.error.message)}</Alert>}
      {query.data?.map((row, index) => (
        <Box key={index} sx={{ py: 1.5, borderBottom: "1px solid #e4eaed" }}>
          <Typography variant="body2">
            {stamp(row.at)} · {t(actions[row.action] || row.action)}
          </Typography>
          {row.detail.fields?.length ? (
            <Typography variant="caption">
              {row.detail.fields.map((f) => t(fields[f] || f)).join(", ")}
            </Typography>
          ) : null}
          {row.detail.reason && (
            <Typography variant="body2">{row.detail.reason}</Typography>
          )}
        </Box>
      ))}
      {query.data?.length === 0 && (
        <Typography>{t("Noch keine Änderungen dokumentiert")}</Typography>
      )}
    </>
  );
}
