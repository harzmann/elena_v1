// Copyright (c) 2026 Jörg Harzmann. Administrative telephony runtime switch.
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Alert, Button, Chip, FormControlLabel, Paper, Stack, Switch, Typography } from "@mui/material";
import { api, post } from "./api";
import { t } from "./i18n";

type Runtime = {
  state: "running" | "off" | "partial" | "stopping";
  services: { asterisk: boolean; turn: boolean };
  active_channels: number | null;
  can_stop: boolean;
};

export default function TelephonyControl({ action }: {
  action: (fn: () => Promise<unknown>, message: string) => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const query = useQuery({
    queryKey: ["telephony-runtime"],
    queryFn: () => api<Runtime>("/telephony/runtime"),
    refetchInterval: 3000,
    retry: false,
  });
  const data = query.data;
  const known = !!data && !query.isError;
  const enabled = !!data && data.state !== "off";
  const labels = {
    running: "läuft", off: "ausgeschaltet", partial: "teilweise verfügbar", stopping: "wird ausgeschaltet",
  };
  async function toggle(next = !enabled) {
    if (!known || busy) return;
    setBusy(true);
    try {
      await action(async () => {
        try {
          await post<Runtime>("/telephony/runtime", { enabled: next });
        } finally {
          await query.refetch();
        }
      }, t("Telefonie-Schaltauftrag verarbeitet"));
    } finally {
      setBusy(false);
    }
  }
  return <Paper variant="outlined" sx={{ p: 3, mb: 3 }}>
    <Stack spacing={2}>
      <Typography variant="h6">{t("Telefonie")}</Typography>
      <Stack direction="row" spacing={2} alignItems="center">
        <FormControlLabel label={t("Telefonie aktivieren")} control={<Switch
          checked={enabled}
          disabled={!known || busy || data?.state === "stopping" || (enabled && !data?.can_stop)}
          onChange={() => void toggle()}
        />} />
        <Chip role="status" label={known ? t(labels[data!.state]) : t("Status unbekannt")}
          color={known && data?.state === "running" ? "success" : "default"} />
      </Stack>
      {known && <Typography variant="body2">
        Asterisk: {t(data!.services.asterisk ? "läuft" : "ausgeschaltet")} · TURN: {t(data!.services.turn ? "läuft" : "ausgeschaltet")}
      </Typography>}
      <Typography variant="body2">{t("Startet Asterisk und TURN. Ausschalten ist bei aktiven Gesprächen gesperrt.")}</Typography>
      {known && data?.state === "partial" && <Alert severity="warning">
        {t("Telefonie ist nur teilweise verfügbar.")}
        <Button disabled={busy} onClick={() => void toggle(true)}>{t("Fehlende Dienste starten")}</Button>
      </Alert>}
      {known && data?.active_channels === null && <Alert severity="warning">{t("Gesprächsstatus unbekannt; Ausschalten gesperrt")}</Alert>}
      {known && !!data?.active_channels && <Alert severity="info">{t("Aktive Gespräche; Ausschalten gesperrt")}</Alert>}
      {query.error && <Alert severity="warning">{t(query.error.message)}</Alert>}
    </Stack>
  </Paper>;
}
