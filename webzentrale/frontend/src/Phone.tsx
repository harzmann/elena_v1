// Copyright (c) 2026 Jörg Harzmann. Personal SIP phone with checked local audio and shared operator queue.
import { t } from "./i18n";
import { useEffect, useRef, useState, useImperativeHandle, type Ref } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  SimpleUser,
  defaultSessionDescriptionHandlerFactory,
} from "sip.js/lib/platform/web";
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  MenuItem,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import PhoneOutlined from "@mui/icons-material/PhoneOutlined";
import HeadsetMicOutlined from "@mui/icons-material/HeadsetMicOutlined";
import CallEnd from "@mui/icons-material/CallEnd";
import MicOff from "@mui/icons-material/MicOff";
import Mic from "@mui/icons-material/Mic";
import { api, post, type Me } from "./api";
import { useAudioWorkplace } from "./useAudioWorkplace";
import AudioSetup from "./AudioSetup";
import OperatorConsole, {
  operatorNames,
  type OperatorLease,
  type QueueRow,
  type WorkspaceState,
} from "./OperatorConsole";

const queueKey = (row: QueueRow) =>
  row.id +
  ":" +
  (row.call_id || "none") +
  ":" +
  (row.updated_at || row.created_at);

interface IncomingCaller {
  kind: string;
  caller_number?: string;
  called_number?: string;
  service_name?: string;
  call_id?: string;
  incident_id?: string | null;
  asset_name?: string;
  customer_name?: string;
  address?: string;
}
export interface PhoneControl {connectCall:(id:string)=>Promise<void>}

export default function Phone({
  onError,
  consoleOpen,
  onConsoleOpen,
  onConsoleClose,
  onIncident,
  controlsRef,
}: {
  onError: (message: string) => void;
  consoleOpen: boolean;
  onConsoleOpen: () => void;
  onConsoleClose: () => void;
  onIncident: (id: string) => void;
  controlsRef?: Ref<PhoneControl>;
}) {
  const qc = useQueryClient(),
    user = useRef<SimpleUser | undefined>(undefined),
    remote = useRef<HTMLAudioElement>(null),
    talkingRef = useRef(false),
    incomingRef = useRef(false),
    ringTimer = useRef<ReturnType<typeof setInterval> | undefined>(undefined),
    instance = useRef(crypto.randomUUID());
  const heartbeatSequence = useRef(0);
  const lastHeartbeat = useRef(0);
  const incomingData = useRef<IncomingCaller | undefined>(undefined);
  const incomingGeneration = useRef(0);
  const mediaReadyCall=useRef("");
  const audio = useAudioWorkplace(remote);
  const [registered, setRegistered] = useState(false),
    [incoming, setIncoming] = useState(false),
    [talking, setTalking] = useState(false),
    [muted, setMuted] = useState(false),
    [busy, setBusy] = useState(false),
    [connecting, setConnecting] = useState(false),
    [mode, setMode] = useState("pause"),
    [audioOpen, setAudioOpen] = useState(false),
    [takeOver, setTakeOver] = useState(false),
    [caller, setCaller] = useState<IncomingCaller | null>(null),
    [callerFailed, setCallerFailed] = useState(false),
    [heartbeatError, setHeartbeatError] = useState("");
  const [dismissed, setDismissed] = useState<Set<string>>(() => new Set());
  const [queueInitialized, setQueueInitialized] = useState(false);
  const state = useRef({ registered, mode, audio });
  state.current = { registered, mode, audio };
  const me = useQuery<Me>({ queryKey: ["me"], queryFn: () => api<Me>("/me") });
  const workspace = useQuery({
    queryKey: ["operator-workspace"],
    queryFn: () => api<WorkspaceState>("/operators/workspace"),
    refetchInterval: 5000,
    refetchIntervalInBackground: true,
  });
  const own = workspace.data?.operators.find(
    (row) => row.subject === me.data?.subject,
  );
  const workspaceRef = useRef(workspace.data);
  workspaceRef.current = workspace.data;
  function openCallerIncident(data?: IncomingCaller) {
    const identity =
      data?.incident_id ||
      (data?.call_id
        ? workspaceRef.current?.queue.find(
            (row) => row.call_id === data.call_id,
          )?.id
        : undefined);
    if (identity) {
      onConsoleClose();
      onIncident(identity);
    }
  }
  const alerts = (workspace.data?.queue || []).filter(
    (row) => !row.assigned_to && !dismissed.has(queueKey(row)),
  );
  const alertToken = alerts.map((row) => queueKey(row)).join("|");
  const acknowledgeAlerts = () =>
    setDismissed(
      (current) => new Set([...current, ...alerts.map((row) => queueKey(row))]),
    );
  useEffect(() => {
    if (consoleOpen) acknowledgeAlerts();
  }, [consoleOpen, alertToken]);
  useEffect(() => {
    if (workspace.data && !queueInitialized) {
      setQueueInitialized(true);
    }
  }, [workspace.data, queueInitialized]);
  async function refresh() {
    await Promise.all([
      qc.invalidateQueries({ queryKey: ["operator-workspace"] }),
      qc.invalidateQueries({ queryKey: ["incidents"] }),
      qc.invalidateQueries({ queryKey: ["calls"] }),
      qc.invalidateQueries({ queryKey: ["incident"] }),
    ]);
  }
  async function heartbeat(overrides: Record<string, unknown> = {}) {
    lastHeartbeat.current = performance.now();
    const current = state.current;
    try {
      const result = await post<OperatorLease>("/operators/heartbeat", {
        session_id: instance.current,
        sequence: ++heartbeatSequence.current,
        mode: current.mode,
        phone_registered: current.registered,
        microphone_ready: current.audio.microphoneReady,
        output_ready: current.audio.outputReady,
        audio_confirmed: current.audio.ready,
        audio_issue: current.audio.issue,
        ...overrides,
      });
      setHeartbeatError("");
      if (current.registered && !result.phone_claimed) {
        setMode("pause");
        if (talkingRef.current || incomingRef.current) {
          onError(
            t(
              "Arbeitsplatzzuordnung wurde geändert. Das laufende Gespräch bleibt bestehen; neue Angebote sind gesperrt.",
            ),
          );
          return result;
        }
        const previous = user.current;
        user.current = undefined;
        setRegistered(false);
        state.current.audio.endCall();
        void previous
          ?.unregister()
          .catch(() => {})
          .finally(() => previous.disconnect());
        onError(
          t("Telefonarbeitsplatz wurde in einem anderen Fenster übernommen."),
        );
      }
      return result;
    } catch (e) {
      setHeartbeatError((e as Error).message);
      throw e;
    }
  }
  async function changeMode(value: string) {
    setMode(value);
    try {
      await heartbeat({ mode: value });
      await refresh();
    } catch (e) {
      onError((e as Error).message);
    }
  }
  async function connectCall(identity:string) {
    if(!state.current.registered||!state.current.audio.ready||talkingRef.current||incomingRef.current)
      throw new Error(t("Headset prüfen, Telefon verbinden und Verfügbarkeit einschalten"));
    const current=state.current.mode;
    if(current!=="available"&&current!=="after_call")
      throw new Error(t("Für die Rufannahme zuerst Verfügbar auswählen."));
    setBusy(true);
    try {
      await heartbeat({mode:"available"});setMode("available");
      await post(`/operators/queue/${identity}/connect`,{session_id:instance.current});
      await refresh();
    } finally {setBusy(false);}
  }
  useImperativeHandle(controlsRef,()=>({connectCall}));
  useEffect(()=>{
    const identity=caller?.call_id;
    const phase=audio.connectionState;
    if(!talking||!identity||!["connected","disconnected","failed","closed"].includes(phase))return;
    const key=identity+":"+phase;
    if(mediaReadyCall.current===key)return;
    let stopped=false;mediaReadyCall.current=key;
    const report=async()=>{
      for(let attempt=0;attempt<3&&!stopped;attempt++){
        try {
          await post(`/calls/${encodeURIComponent(identity)}/${phase==="connected"?"media-ready":"media-lost"}`);
          if(!stopped)await refresh();return;
        }catch(e){
          if(attempt===2&&!stopped){mediaReadyCall.current="";onError((e as Error).message);}
          else await new Promise(resolve=>setTimeout(resolve,1000));
        }
      }
    };
    void report();return()=>{stopped=true;};
  },[talking,audio.connectionState,caller?.call_id]);
  useEffect(() => {
    const interval = setInterval(() => void heartbeat().catch(() => {}), 15000);
    const visible = () => {
      if (document.visibilityState === "visible")
        void heartbeat()
          .then(refresh)
          .catch(() => {});
    };
    document.addEventListener("visibilitychange", visible);
    return () => {
      clearInterval(interval);
      document.removeEventListener("visibilitychange", visible);
    };
  }, []);
  useEffect(() => {
    if (workspace.data && performance.now() - lastHeartbeat.current >= 10000)
      void heartbeat().catch(() => {});
  }, [workspace.dataUpdatedAt]);
  useEffect(() => {
    void heartbeat().catch(() => {});
  }, [registered, mode, audio.ready, audio.issue]);
  useEffect(() => {
    if (!audio.ready && mode === "available") setMode("pause");
  }, [audio.ready, mode]);
  useEffect(
    () => () => {
      const phone = user.current;
      user.current = undefined;
      if (phone)
        void phone
          .unregister()
          .catch(() => {})
          .finally(() => phone.disconnect());
    },
    [],
  );
  useEffect(() => {
    if (!incoming) return;
    void audio.ring();
    ringTimer.current = setInterval(() => void audio.ring(), 1800);
    return () => {
      if (ringTimer.current) clearInterval(ringTimer.current);
    };
  }, [incoming]);
  useEffect(() => {
    if (!queueInitialized || !alertToken || incoming || talking || audioOpen)
      return;
    void audio.ring();
    const interval = setInterval(() => void audio.ring(), 3000);
    return () => clearInterval(interval);
  }, [queueInitialized, alertToken, incoming, talking, audioOpen]);
  async function releaseOffer(session: string = instance.current) {
    setBusy(true);
    try {
      await post("/operators/release-offer", { session_id: session });
      await refresh();
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  // The operator's connect gesture opens the audio context before the personal phone is registered.
  async function connect(force = false) {
    if (connecting || talkingRef.current || incomingRef.current) return;
    setConnecting(true);
    try {
      const previous = user.current;
      user.current = undefined;
      await previous?.disconnect().catch(() => {});
      await audio.wake();
      const profile = await api<{
        configured: boolean;
        websocket: string;
        uri: string;
        username: string;
        password: string;
        ice_servers: RTCIceServer[];
      }>("/telephony/profile");
      if (!profile.configured)
        throw new Error(
          t(
            "Für dein Konto ist noch kein persönlicher SIP-Arbeitsplatz eingerichtet.",
          ),
        );
      await post("/operators/lease", {
        session_id: instance.current,
        take_over: force,
      });
      const phone = new SimpleUser(profile.websocket, {
        aor: profile.uri,
        media: {
          constraints: { audio: true, video: false },
          remote: { audio: remote.current! },
        },
        userAgentOptions: {
          authorizationUsername: profile.username,
          authorizationPassword: profile.password,
          logLevel: "error",
          sessionDescriptionHandlerFactory:
            defaultSessionDescriptionHandlerFactory((constraints, sdh) =>
              state.current.audio.captureForCall(constraints, sdh),
            ),
          sessionDescriptionHandlerFactoryOptions: {
            peerConnectionConfiguration: { iceServers: profile.ice_servers },
          },
        },
        delegate: {
          onRegistered: () => {
            if (user.current === phone) setRegistered(true);
          },
          onUnregistered: () => {
            if (user.current === phone) {
              setRegistered(false);
              setMode("pause");
            }
          },
          onServerDisconnect: () => {
            if (user.current === phone) {
              setRegistered(false);
              setMode("pause");
            }
          },
          onCallReceived: () => {
            if (user.current !== phone) return;
            const generation = ++incomingGeneration.current;
            incomingRef.current = true;
            setIncoming(true);
            setCaller(null);
            setCallerFailed(false);
            incomingData.current = undefined;
            mediaReadyCall.current="";
            void api<IncomingCaller>("/telephony/incoming")
              .then((data) => {
                if (
                  user.current !== phone ||
                  generation !== incomingGeneration.current
                )
                  return;
                incomingData.current = data;
                setCaller(data);
                if (talkingRef.current) openCallerIncident(data);
              })
              .catch(() => setCallerFailed(true));
          },
          onCallAnswered: () => {
            if (user.current !== phone) return;
            incomingRef.current = false;
            talkingRef.current = true;
            setIncoming(false);
            setTalking(true);
            setMuted(false);
            openCallerIncident(incomingData.current);
            const generation = incomingGeneration.current;
            if (!incomingData.current?.incident_id)
              void api<IncomingCaller>("/telephony/incoming")
                .then((data) => {
                  if (
                    user.current === phone &&
                    talkingRef.current &&
                    generation === incomingGeneration.current
                  ) {
                    incomingData.current = data;
                    setCaller(data);
                    openCallerIncident(data);
                  }
                })
                .catch(() => setCallerFailed(true));
            void state.current.audio
              .routeOutput()
              .then(async () => {
                if (remote.current?.srcObject) await remote.current.play();
              })
              .catch((e) => {
                state.current.audio.outputProblem(e);
                onError((e as Error).message);
              });
            void refresh();
          },
          onCallHangup: () => {
            if (user.current !== phone) return;
            incomingGeneration.current++;
            incomingData.current = undefined;
            incomingRef.current = false;
            const spoke = talkingRef.current;
            talkingRef.current = false;
            setIncoming(false);
            setTalking(false);
            setMuted(false);
            state.current.audio.endCall();
            if (spoke) setMode("after_call");
            void refresh();
          },
        },
      });
      user.current = phone;
      await phone.connect();
      await phone.register();
      setTakeOver(false);
    } catch (e) {
      const previous = user.current;
      user.current = undefined;
      void previous?.disconnect().catch(() => {});
      setRegistered(false);
      if ((e as Error).message.includes("anderen Fenster")) setTakeOver(true);
      onError((e as Error).message);
    } finally {
      setConnecting(false);
    }
  }
  async function act(action: () => Promise<unknown>) {
    setBusy(true);
    try {
      await action();
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function hangup() {
    const phone = user.current;
    const generation = incomingGeneration.current;
    const data = incomingData.current || await api<IncomingCaller>("/telephony/incoming");
    if (generation !== incomingGeneration.current || user.current !== phone) return;
    if (data.call_id) {
      await post(`/calls/${encodeURIComponent(data.call_id)}/hangup`);
    } else if (data.kind !== "unknown") {
      throw new Error(t("Gesprächszuordnung fehlt. Auflegen erneut versuchen."));
    }
    if (generation === incomingGeneration.current && user.current === phone && talkingRef.current)
      await phone?.hangup();
    await refresh();
  }
  const callControls = talking ? (
    <Stack direction="row" flexWrap="wrap" gap={1}>
      <Button
        onClick={() => {
          if (muted) user.current?.unmute();
          else user.current?.mute();
          setMuted(!muted);
        }}
      >
        {t(muted ? "Mikrofon an" : "Stumm")}
      </Button>
      <Button
        color="error"
        disabled={busy}
        onClick={() => act(hangup)}
      >
        {t("Auflegen")}
      </Button>
    </Stack>
  ) : null;
  const workplaceControls = (
    <Stack spacing={1}>
      {alerts.length > 0 && (
        <Alert
          severity="warning"
          action={
            <Button onClick={acknowledgeAlerts}>
              {t("Hinweis lokal quittieren")}
            </Button>
          }
        >
          {t(
            "Neue Notrufe warten. Die Quittierung beendet nur Ton und Popup an diesem Arbeitsplatz.",
          )}
        </Alert>
      )}
      <Stack direction="row" alignItems="center" flexWrap="wrap" gap={1}>
        <Button
          size="small"
          variant={registered ? "outlined" : "contained"}
          disabled={connecting || busy || incoming || talking}
          startIcon={<PhoneOutlined />}
          onClick={() =>
            registered
              ? act(async () => {
                  const phone = user.current;
                  user.current = undefined;
                  await phone?.unregister();
                  await phone?.disconnect();
                  setRegistered(false);
                  setMode("pause");
                  await heartbeat({ phone_registered: false, mode: "pause" });
                  await post("/operators/disconnect", {
                    session_id: instance.current,
                  });
                })
              : connect()
          }
        >
          {t(
            connecting
              ? "Telefon wird verbunden …"
              : registered
                ? "Telefon registriert"
                : "Telefon verbinden",
          )}
        </Button>
        <Button
          variant="outlined"
          color={audio.ready ? "success" : "primary"}
          onClick={() => setAudioOpen(true)}
        >
          {t(audio.ready ? "Headset geprüft" : "Headset prüfen")}
        </Button>
        <TextField
          select
          size="small"
          label={t("Meine Verfügbarkeit")}
          value={mode}
          sx={{ minWidth: 200 }}
          onChange={(event) => void changeMode(event.target.value)}
          SelectProps={{
            SelectDisplayProps: {
              "aria-label": t("Meine Verfügbarkeit"),
              "aria-labelledby": undefined,
            },
          }}
        >
          <MenuItem
            value="available"
            disabled={!registered || !audio.ready || talking}
          >
            {t("Verfügbar")}
          </MenuItem>
          <MenuItem value="pause">{t("Pause / nicht verfügbar")}</MenuItem>
          <MenuItem value="after_call">{t("Nachbearbeitung")}</MenuItem>
        </TextField>
        {mode === "after_call" && !talking && (
          <Button variant="contained" disabled={busy || !registered || !audio.ready}
            onClick={() => void changeMode("available")}>
            {t("Wieder verfügbar")}
          </Button>
        )}
      </Stack>
      <Typography variant="body2">
        {t("Serverstatus")}:{" "}
        {t(
          own
            ? operatorNames[own.status] || own.status
            : "Arbeitsplatz wird angemeldet",
        )}
      </Typography>
      {!audio.ready && (
        <Typography variant="caption">
          {t("Für neue Notrufübernahmen zuerst Mikrofon und Ausgabe prüfen.")}
        </Typography>
      )}
      {heartbeatError && (
        <Alert severity="error">
          {t("Arbeitsplatzmeldung fehlgeschlagen: {0}", {
            "0": heartbeatError,
          })}
        </Alert>
      )}
      {callControls}
    </Stack>
  );
  return (
    <>
      <audio ref={remote} autoPlay />
      <Stack direction="row" gap={0.5} alignItems="center">
        {mode === "after_call" && !talking && (
          <Button size="small" disabled={busy || !registered || !audio.ready}
            onClick={() => void changeMode("available")}>
            {t("Wieder verfügbar")}
          </Button>
        )}
        {!talking && (
          <Button
            size="small"
            disabled={connecting || busy || incoming || talking}
            variant={registered ? "outlined" : "contained"}
            startIcon={<PhoneOutlined />}
            onClick={() => (registered ? onConsoleOpen() : connect())}
            aria-label={t(
              connecting
                ? "Verbinde …"
                : registered
                  ? "Telefon registriert"
                  : "Telefon verbinden",
            )}
            sx={{
              minWidth: { xs: 34, sm: 64 },
              "& .MuiButton-startIcon": { mr: { xs: 0, sm: 1 } },
            }}
          >
            <Box
              component="span"
              sx={{ display: { xs: "none", sm: "inline" } }}
            >
              {t(
                connecting
                  ? "Verbinde …"
                  : registered
                    ? "Telefon registriert"
                    : "Telefon verbinden",
              )}
            </Box>
          </Button>
        )}
        {talking && (
          <>
            {audio.connectionState!=="connected"&&<Chip size="small" color="warning" label={t(["failed","disconnected","closed"].includes(audio.connectionState)?"Audioverbindung unterbrochen":"Audio wird verbunden")}/>}
            <IconButton
              aria-label={t(muted ? "Mikrofon an" : "Stumm")}
              onClick={() => {
                if (muted) user.current?.unmute();
                else user.current?.mute();
                setMuted(!muted);
              }}
            >
              {muted ? <MicOff /> : <Mic />}
            </IconButton>
            <IconButton
              color="error"
              aria-label={t("Auflegen")}
              disabled={busy}
              onClick={() => act(hangup)}
            >
              <CallEnd />
            </IconButton>
          </>
        )}
        <Tooltip title={t(audio.ready ? "Headset geprüft" : "Headset prüfen")}>
          <IconButton
            aria-label={t(audio.ready ? "Headset geprüft" : "Headset prüfen")}
            color={
              audio.ready
                ? "success"
                : audio.issue === "untested"
                  ? "default"
                  : "warning"
            }
            onClick={() => setAudioOpen(true)}
          >
            <HeadsetMicOutlined />
          </IconButton>
        </Tooltip>
        <Tooltip title={t("Operatoren & Notrufwarteschlange")}>
          <Chip
            component="button"
            clickable
            size="small"
            color={own?.status === "available" ? "success" : "default"}
            label={workspace.data?.queue.length || 0}
            onClick={onConsoleOpen}
            aria-label={t("Operatorstatus und Warteschlange anzeigen")}
            sx={{ display: { xs: talking ? "none" : "flex", sm: "flex" } }}
          />
        </Tooltip>
      </Stack>
      <OperatorConsole
        administrator={!!me.data?.roles.includes("operator_admin")}
        onTakeover={async (item, reason) => {
          await act(async () => {
            await post(`/operators/incidents/${item.id}/takeover`, {
              expected_owner: item.assigned_to,
              reason,
            });
            await refresh();
          });
        }}
        open={consoleOpen}
        onClose={onConsoleClose}
        data={workspace.data}
        loading={workspace.isPending}
        error={workspace.error?.message}
        own={own}
        sessionId={instance.current}
        controls={workplaceControls}
        onIncident={(identity) => {
          acknowledgeAlerts();
          onIncident(identity);
        }}
        onRelease={(session) => void releaseOffer(session)}
        busy={busy}
        ready={registered && audio.ready && (mode === "available" || mode === "after_call")}
        onConnect={(identity) =>
          act(()=>connectCall(identity))
        }
      />
      <Dialog open={takeOver} onClose={() => setTakeOver(false)}>
        <DialogTitle>{t("Telefonarbeitsplatz übernehmen?")}</DialogTitle>
        <DialogContent>
          {t(
            "Ein anderes Fenster dieses Kontos verwendet den Telefonarbeitsplatz. Ohne laufendes Gespräch kann dieser Arbeitsplatz hier übernommen werden.",
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTakeOver(false)}>{t("Abbrechen")}</Button>
          <Button
            onClick={() => {
              setTakeOver(false);
              void connect(true);
            }}
          >
            {t("Hier übernehmen")}
          </Button>
        </DialogActions>
      </Dialog>
      <Dialog
        open={
          queueInitialized &&
          alerts.length > 0 &&
          !incoming &&
          !talking &&
          !consoleOpen &&
          !audioOpen
        }
        onClose={() =>
          setDismissed(
            (current) =>
              new Set([...current, ...alerts.map((row) => queueKey(row))]),
          )
        }
      >
        <DialogTitle>{t("Offene Notrufe benötigen Bearbeitung")}</DialogTitle>
        <DialogContent>
          <Stack spacing={2}>
            <Alert severity="warning">
              {t(
                "{0} nicht übernommene Notrufvorgänge warten in der gemeinsamen Warteschlange.",
                { "0": alerts.length },
              )}
            </Alert>
            {alerts.slice(0, 3).map((row) => (
              <Typography key={row.id}>
                {[row.title, row.customer_name, row.asset_name]
                  .filter(Boolean)
                  .join(" · ")}
              </Typography>
            ))}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() =>
              setDismissed(
                (current) =>
                  new Set([...current, ...alerts.map((row) => queueKey(row))]),
              )
            }
          >
            {t("Hinweis schließen")}
          </Button>
          <Button variant="contained" onClick={() => {
            acknowledgeAlerts();
            onConsoleOpen();
          }}>
            {t("Warteschlange öffnen")}
          </Button>
        </DialogActions>
      </Dialog>
      <Dialog open={incoming}>
        <DialogTitle>{t("Eingehendes Gespräch")}</DialogTitle>
        <DialogContent>
          <Stack spacing={2}>
            <Alert severity="info">
              {(caller || callerFailed) && (
                <>
                  <strong>
                    {callerFailed
                      ? t("Anrufdaten im Leitstand prüfen")
                      : caller?.kind === "service"
                        ? `${caller.service_name || t("Serviceanruf")} · ${caller.caller_number || t("Anonym")} → ${caller.called_number || "–"}`
                        : caller?.kind === "alarm"
                          ? t("ELENA-Notruf")
                          : caller?.kind === "callback"
                            ? t("Rückruf zur Anlage")
                            : t("Sprachverbindung – Zuordnung prüfen")}
                  </strong>
                  <br />
                </>
              )}
              {t("Headset prüfen und Gespräch ausdrücklich annehmen. ")}
            </Alert>
            {caller?.asset_name && (
              <Typography fontWeight={650}>{caller.asset_name}</Typography>
            )}
            {(caller?.customer_name || caller?.address) && (
              <Typography variant="body2">
                {[caller.customer_name, caller.address]
                  .filter(Boolean)
                  .join(" · ")}
              </Typography>
            )}
            {!audio.ready && (
              <Alert severity="warning">
                {t(
                  "Audioprüfung ist nicht abgeschlossen. Die Annahme fordert den Mikrofonzugriff an.",
                )}
              </Alert>
            )}
            <Button onClick={() => setAudioOpen(true)}>
              {t("Headset prüfen")}
            </Button>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button
            color="error"
            disabled={busy}
            onClick={() =>
              act(async () => {
                await user.current?.decline();
                setIncoming(false);
                await releaseOffer();
              })
            }
          >
            {t("Ablehnen")}
          </Button>
          <Button
            variant="contained"
            disabled={busy}
            onClick={() => act(() => user.current!.answer())}
          >
            {t("Gespräch annehmen")}
          </Button>
        </DialogActions>
      </Dialog>
      <AudioSetup
        open={audioOpen}
        onClose={() => setAudioOpen(false)}
        audio={audio}
      />
    </>
  );
}
