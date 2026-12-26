// Copyright (c) 2026 Jörg Harzmann. User-confirmed headset diagnostics without recording or server device identifiers.
import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  LinearProgress,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import type { AudioWorkplace } from "./useAudioWorkplace";
import { t } from "./i18n";
export default function AudioSetup({
  open,
  onClose,
  audio,
}: {
  open: boolean;
  onClose: () => void;
  audio: AudioWorkplace;
}) {
  const [heard, setHeard] = useState(false),
    [microphone, setMicrophone] = useState(false),
    [tonePlayed, setTonePlayed] = useState(false);
  useEffect(() => {
    if (
      audio.issue === "device_changed" ||
      audio.issue === "permission_denied" ||
      audio.issue === "missing_device"
    ) {
      setHeard(false);
      setMicrophone(false);
      setTonePlayed(false);
    }
  }, [audio.issue]);
  const inputs = audio.devices.filter((d) => d.kind === "audioinput"),
    outputs = audio.devices.filter((d) => d.kind === "audiooutput");
  const issueNames: Record<string, string> = {
    none: "Audio geprüft",
    untested: "Audio noch nicht vollständig geprüft",
    permission_denied: "Mikrofonzugriff wurde nicht erlaubt",
    missing_device: "Audiogerät fehlt oder ist nicht verfügbar",
    output_error: "Audioausgabe konnte nicht eingerichtet werden",
    device_changed: "Audiogeräte wurden geändert; bitte erneut prüfen",
  };
  const close = () => {
    audio.stopPreview();
    onClose();
  };
  return (
    <Dialog open={open} onClose={close} fullWidth maxWidth="sm">
      <DialogTitle>{t("Headset & Audio prüfen")}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} pt={1}>
          <Alert
            severity={
              audio.ready
                ? "success"
                : audio.issue === "untested"
                  ? "info"
                  : "warning"
            }
          >
            {t(issueNames[audio.issue])}
          </Alert>
          <Typography variant="body2">
            {t(
              "USB-Headset anschließen, Mikrofon und Ausgabe auswählen. Der Test bleibt lokal; es wird nichts aufgezeichnet.",
            )}
          </Typography>
          <TextField
            select
            label={t("Mikrofon")}
            value={audio.input}
            disabled={audio.busy}
            onChange={(event) => {
              setMicrophone(false);
              audio.confirmMic(false);
              void audio.switchInput(event.target.value);
            }}
            SelectProps={{
              SelectDisplayProps: {
                "aria-label": t("Mikrofon"),
                "aria-labelledby": undefined,
              },
            }}
          >
            <MenuItem value="">
              {t("Windows-/Browser-Standardmikrofon")}
            </MenuItem>
            {inputs
              .filter((d) => d.deviceId && d.deviceId !== "default")
              .map((d, i) => (
                <MenuItem key={d.deviceId} value={d.deviceId}>
                  {d.label || t("Mikrofon {0}", { "0": i + 1 })}
                </MenuItem>
              ))}
            {audio.input && !inputs.some((d) => d.deviceId === audio.input) && (
              <MenuItem value={audio.input} disabled>
                {t("Gespeichertes Mikrofon nicht erkannt")}
              </MenuItem>
            )}
          </TextField>
          <TextField
            select
            label={t("Gesprächs- und Klingeltonausgabe")}
            value={audio.output}
            disabled={audio.busy}
            onChange={(event) => {
              setHeard(false);
              setTonePlayed(false);
              audio.confirmOutput(false);
              void audio.switchOutput(event.target.value);
            }}
            SelectProps={{
              SelectDisplayProps: {
                "aria-label": t("Gesprächs- und Klingeltonausgabe"),
                "aria-labelledby": undefined,
              },
            }}
          >
            <MenuItem value="">
              {t("Windows-/Browser-Standardausgabe")}
            </MenuItem>
            {outputs
              .filter((d) => d.deviceId && d.deviceId !== "default")
              .map((d, i) => (
                <MenuItem key={d.deviceId} value={d.deviceId}>
                  {d.label || t("Audioausgabe {0}", { "0": i + 1 })}
                </MenuItem>
              ))}
            {audio.output &&
              !outputs.some((d) => d.deviceId === audio.output) && (
                <MenuItem value={audio.output} disabled>
                  {t("Gespeicherte Audioausgabe nicht erkannt")}
                </MenuItem>
              )}
          </TextField>
          <Typography variant="body2">
            {t("Mikrofonberechtigung")}:{" "}
            {t(
              audio.permission === "granted"
                ? "Erlaubt"
                : audio.permission === "denied"
                  ? "Gesperrt"
                  : "Noch nicht bestätigt",
            )}
          </Typography>
          <Button
            disabled={audio.busy}
            variant="outlined"
            onClick={() => {
              setMicrophone(false);
              audio.confirmMic(false);
              void audio.startTest();
            }}
          >
            {t("Mikrofon testen / Geräte erkennen")}
          </Button>
          <Typography variant="body2">
            {t(
              audio.testing
                ? "Bitte kurz sprechen. Pegeltest läuft höchstens 20 Sekunden."
                : "Pegeltest ist beendet.",
            )}
          </Typography>
          <LinearProgress
            variant="determinate"
            value={audio.level}
            aria-label={t("Mikrofonpegel")}
          />
          <Typography variant="caption">
            {t("Höchster Eingangspegel: {0} %", { "0": audio.peak })}
          </Typography>
          {audio.testing && (
            <Button onClick={audio.stopPreview}>
              {t("Pegeltest beenden")}
            </Button>
          )}
          <FormControlLabel
            control={
              <Checkbox
                checked={microphone && audio.microphoneReady}
                disabled={audio.peak < 2 || audio.permission !== "granted"}
                onChange={(_, checked) => {
                  setMicrophone(checked);
                  audio.confirmMic(checked);
                }}
              />
            }
            label={t("Mein ausgewähltes Mikrofon reagiert auf Sprache")}
          />
          <Button
            disabled={audio.busy}
            variant="outlined"
            onClick={async () => {
              setHeard(false);
              setTonePlayed(await audio.tone());
            }}
          >
            {t("Testton auf gewählter Ausgabe abspielen")}
          </Button>
          <FormControlLabel
            control={
              <Checkbox
                checked={heard && audio.outputReady}
                disabled={!tonePlayed}
                onChange={(_, checked) => {
                  setHeard(checked);
                  audio.confirmOutput(checked);
                }}
              />
            }
            label={t("Ich habe den Testton im gewünschten Headset gehört")}
          />
          <Typography variant="caption">
            {t(
              "Ein erkanntes Headset bestätigt keine funktionierende Sprachverbindung. Hardware-Stummschaltung bitte am Headset prüfen.",
            )}
          </Typography>
          {audio.error && <Alert severity="error">{t(audio.error)}</Alert>}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={close}>{t("Schließen")}</Button>
      </DialogActions>
    </Dialog>
  );
}
