// Copyright (c) 2026 Jörg Harzmann. Shared persistent alarm queue and independently displayed operator and audio status.
import { useState, type ReactNode } from "react";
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
  LinearProgress,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { getLocale, t } from "./i18n";
export interface OperatorRow {
  subject: string;
  display_name: string;
  endpoint: string;
  configured: boolean;
  logged_in: boolean;
  phone_registered: boolean | null;
  status: string;
  active_calls: string[];
  pending_calls: string[];
  reserved_call_id: string | null;
  audio_ready: boolean;
  last_seen: string | null;
}
export interface QueueRow {
  id: string;
  title: string;
  category: string;
  status: string;
  assigned_to: string | null;
  created_at: string;
  updated_at?: string;
  asset_id: string | null;
  asset_name: string;
  customer_name: string;
  address: string;
  call_id: string | null;
  call_state: string;
  call_kind: string | null;
}
export interface OperatorLease {
  id: string;
  mode: string;
  phone_claimed: boolean;
  active_call_id: string | null;
  last_seen: string;
}
export interface WorkspaceState {
  operators: OperatorRow[];
  queue: QueueRow[];
  sessions: OperatorLease[];
  runtime_known: boolean;
  presence_seconds: number;
  server_time: string;
  voice_capacity?: number;
  voice_in_use?: number;
}
export const operatorNames: Record<string, string> = {
  offline: "Nicht angemeldet",
  available: "Verfügbar",
  talking: "Im Gespräch",
  connecting: "Audio wird verbunden",
  offered: "Gesprächsangebot",
  after_call: "Nachbearbeitung",
  pause: "Pause / nicht verfügbar",
  unknown: "Verbindung unbestätigt",
  not_ready: "Arbeitsplatz nicht bereit",
};
const stamp = (value?: string | null) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";
export default function OperatorConsole({
  open,
  onClose,
  data,
  loading,
  error,
  own,
  sessionId,
  controls,
  onConnect,
  onIncident,
  onRelease,
  busy,
  ready,
  administrator,
  onTakeover,
}: {
  open: boolean;
  onClose: () => void;
  data?: WorkspaceState;
  loading: boolean;
  error?: string;
  own?: OperatorRow;
  sessionId: string;
  controls: ReactNode;
  onConnect: (call: string) => void;
  onIncident: (id: string) => void;
  onRelease: (session: string) => void;
  busy: boolean;
  ready: boolean;
  administrator: boolean;
  onTakeover: (item: QueueRow, reason: string) => Promise<void>;
}) {
  const [takeover, setTakeover] = useState<QueueRow | null>(null);
  const [reason, setReason] = useState("");
  return (
    <>
      <Dialog open={open} onClose={onClose} fullWidth maxWidth="lg">
        <DialogTitle>{t("Operatoren & Notrufwarteschlange")}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} pt={1}>
            {loading && <LinearProgress />}
            {error && <Alert severity="error">{t(error)}</Alert>}
            {!data?.runtime_known && (
              <Alert severity="warning">
                {t(
                  "Telefoniezustand ist nicht bestätigt. Neue Gesprächsangebote sind gesperrt.",
                )}
              </Alert>
            )}
            <Paper variant="outlined" sx={{ p: 2 }}>
              <Typography variant="h6" mb={1}>
                {t("Mein Arbeitsplatz")}
              </Typography>
              {controls}
            </Paper>
            <Typography variant="h6">{t("Operatorübersicht")}</Typography>
            <Typography variant="caption">
              {t(
                "Anmeldung, Telefonregistrierung und lokal bestätigte Audiobereitschaft werden getrennt angezeigt. Veraltete Browsermeldungen gelten nicht als verfügbar.",
              )}
            </Typography>
            <Box
              sx={{
                display: "grid",
                gridTemplateColumns: {
                  xs: "1fr",
                  md: "repeat(2,minmax(0,1fr))",
                },
                gap: 2,
              }}
            >
              {data?.operators.map((operator) => (
                <Paper
                  variant="outlined"
                  key={operator.subject}
                  sx={{ p: 2, overflowWrap: "anywhere" }}
                >
                  <Typography fontWeight={650}>
                    {operator.display_name}
                    {own?.subject === operator.subject
                      ? " · " + t("Mein Konto")
                      : ""}
                  </Typography>
                  <Chip
                    size="small"
                    sx={{ my: 1 }}
                    label={t(operatorNames[operator.status] || operator.status)}
                    color={
                      operator.status === "available"
                        ? "success"
                        : operator.status === "talking" ||
                            operator.status === "offered" || operator.status === "connecting"
                          ? "warning"
                          : "default"
                    }
                  />
                  <Typography variant="body2">
                    {t("SIP-Arbeitsplatz")}:{" "}
                    {operator.endpoint || t("Nicht eingerichtet")}
                  </Typography>
                  <Typography variant="body2">
                    {t("Browser angemeldet")}:{" "}
                    {t(operator.logged_in ? "Ja" : "Nein")}
                  </Typography>
                  <Typography variant="body2">
                    {t("Telefon registriert")}:{" "}
                    {t(
                      operator.phone_registered === null
                        ? "Nicht bestätigt"
                        : operator.phone_registered
                          ? "Ja"
                          : "Nein",
                    )}
                  </Typography>
                  <Typography variant="body2">
                    {t("Audio lokal bestätigt")}:{" "}
                    {t(operator.audio_ready ? "Ja" : "Nein")}
                  </Typography>
                  <Typography variant="caption">
                    {t("Letzte Arbeitsplatzmeldung")}:{" "}
                    {stamp(operator.last_seen)}
                  </Typography>
                  {data.queue
                    .filter(
                      (item) =>
                        item.assigned_to === operator.subject ||
                        (!!item.call_id &&
                          [
                            ...operator.active_calls,
                            ...operator.pending_calls,
                            operator.reserved_call_id,
                          ].includes(item.call_id)),
                    )
                    .map((item) => (
                      <Typography key={item.id} variant="body2">
                        {t("Vorgang")}:{" "}
                        {[item.title, item.asset_name]
                          .filter(Boolean)
                          .join(" · ")}
                      </Typography>
                    ))}
                  {operator.active_calls.includes("external") && (
                    <Typography variant="body2">
                      {t("Weitere Sprachverbindung aktiv")}
                    </Typography>
                  )}
                  {!operator.configured && (
                    <Alert severity="info" sx={{ mt: 1 }}>
                      {t(
                        "Für dieses Konto ist noch kein persönlicher SIP-Arbeitsplatz eingerichtet.",
                      )}
                    </Alert>
                  )}
                </Paper>
              ))}
            </Box>
            {data?.sessions
              .filter((session) => session.active_call_id)
              .map((session) => (
                <Alert
                  severity="info"
                  key={session.id}
                  action={
                    <Button
                      disabled={
                        busy ||
                        !!own?.active_calls.length ||
                        !data.runtime_known
                      }
                      onClick={() => onRelease(session.id)}
                    >
                      {t("Freigeben")}
                    </Button>
                  }
                >
                  {t(
                    session.id === sessionId
                      ? "Mein Arbeitsplatz besitzt eine Gesprächszuordnung. Ein aktives Gespräch wird nicht freigegeben."
                      : "Ein anderes Fenster meines Kontos besitzt noch eine Gesprächszuordnung.",
                  )}
                </Alert>
              ))}
            <Divider />
            <Typography variant="body2">
              {t("Sprachplätze belegt: {0} von {1}", {
                "0": data?.voice_in_use ?? 0,
                "1": data?.voice_capacity ?? 2,
              })}
            </Typography>
            <Typography variant="h6">
              {t("Gemeinsame Notrufwarteschlange")}
            </Typography>
            <Typography variant="caption">
              {t(
                "Älteste Vorgänge zuerst. Auflegen beendet die Sprachverbindung. Befreiung oder Fehlalarm schließen den Vorgang und beenden zugehörige Gespräche.",
              )}
            </Typography>
            {!data?.queue.length && !loading && (
              <Alert severity="success">
                {t("Keine offenen Notrufvorgänge.")}
              </Alert>
            )}
            {data?.queue.map((item) => {
              const wait = Math.max(
                  0,
                  Math.floor((Date.now() - Date.parse(item.created_at)) / 1000),
                ),
                owner = data.operators.find(
                  (row) => row.subject === item.assigned_to,
                );
              return (
                <Paper
                  component="article"
                  aria-label={item.title}
                  key={item.id}
                  variant="outlined"
                  sx={{
                    p: 2,
                    borderColor:
                      !item.assigned_to && wait >= 60
                        ? "warning.main"
                        : "divider",
                    overflowWrap: "anywhere",
                  }}
                >
                  <Stack spacing={1}>
                    <Typography fontWeight={650}>{item.title}</Typography>
                    <Typography variant="body2">
                      {[item.customer_name, item.asset_name, item.address]
                        .filter(Boolean)
                        .join(" · ") || t("Identifikation prüfen")}
                    </Typography>
                    <Stack direction="row" flexWrap="wrap" gap={1}>
                      <Chip
                        size="small"
                        label={
                          item.assigned_to
                            ? t("Bearbeitung: {0}", {
                                "0": owner?.display_name || item.assigned_to,
                              })
                            : t("Noch nicht übernommen")
                        }
                        color={item.assigned_to ? "default" : "warning"}
                      />
                      <Chip
                        size="small"
                        label={t("Offen seit {0} min", {
                          "0": Math.floor(wait / 60),
                        })}
                      />
                    </Stack>
                    <Typography variant="caption">
                      {stamp(item.created_at)} ·{" "}
                      {t(
                        item.call_state === "waiting"
                          ? "Sprachverbindung wartet"
                          : item.call_state === "connecting"
                            ? "Audio wird verbunden"
                          : item.call_state === "connected"
                            ? "Sprachverbindung aktiv"
                            : item.call_state === "identifying"
                              ? "P100-Identifikation läuft"
                              : "Kein aktives Gespräch",
                      )}
                    </Typography>
                    <Stack direction="row" gap={1} flexWrap="wrap">
                      {administrator &&
                        item.assigned_to &&
                        item.assigned_to !== own?.subject &&
                        item.call_state !== "connected" && (
                          <Button
                            disabled={busy || !data.runtime_known}
                            onClick={() => {
                              setTakeover(item);
                              setReason("");
                            }}
                          >
                            {t("Bearbeitung administrativ übernehmen")}
                          </Button>
                        )}
                      <Button
                        variant="outlined"
                        onClick={() => {
                          onClose();
                          onIncident(item.id);
                        }}
                      >
                        {t("Vorgang öffnen")}
                      </Button>
                      <Button
                        variant="contained"
                        disabled={
                          busy ||
                          !ready ||
                          (data.voice_in_use ?? 0) >=
                            (data.voice_capacity ?? 2) ||
                          !["available","after_call"].includes(own?.status||"") ||
                          !item.call_id ||
                          item.call_state !== "waiting" ||
                          (!!item.assigned_to &&
                            item.assigned_to !== own?.subject)
                        }
                        onClick={() => onConnect(item.call_id!)}
                      >
                        {t(own?.status==="after_call"?"Nachbearbeitung beenden und Gespräch übernehmen":"Gespräch übernehmen und verbinden")}
                      </Button>
                    </Stack>
                    {item.call_state==="waiting"&&!ready&&<Typography variant="caption">{t("Rufannahme gesperrt: Telefon und Headset prüfen oder den Arbeitsplatz auf Verfügbar setzen.")}</Typography>}
                  </Stack>
                </Paper>
              );
            })}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose}>{t("Schließen")}</Button>
        </DialogActions>
      </Dialog>
      <Dialog
        open={!!takeover}
        onClose={() => !busy && setTakeover(null)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>{t("Bearbeitung administrativ übernehmen")}</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            {t(
              "Nur offene Vorgänge ohne laufende Sprachverbindung können übernommen werden. Die Begründung wird protokolliert.",
            )}
          </Alert>
          <Typography mb={2}>{takeover?.title}</Typography>
          <TextField
            autoFocus
            fullWidth
            multiline
            label={t("Begründung")}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            slotProps={{ htmlInput: { maxLength: 2000 } }}
          />
        </DialogContent>
        <DialogActions>
          <Button disabled={busy} onClick={() => setTakeover(null)}>
            {t("Abbrechen")}
          </Button>
          <Button
            disabled={busy || !reason.trim()}
            onClick={async () => {
              if (takeover) {
                await onTakeover(takeover, reason.trim());
                setTakeover(null);
              }
            }}
          >
            {t("Übernehmen")}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
