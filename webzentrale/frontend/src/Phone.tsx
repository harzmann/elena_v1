import { useEffect, useRef, useState } from "react";
import { SimpleUser } from "sip.js/lib/platform/web";
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
} from "@mui/material";
import PhoneOutlined from "@mui/icons-material/PhoneOutlined";
import { api } from "./api";

export default function Phone({
  onError,
}: {
  onError: (message: string) => void;
}) {
  const user = useRef<SimpleUser | undefined>(undefined);
  const audio = useRef<HTMLAudioElement>(null);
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
  const [registered, setRegistered] = useState(false),
    [incoming, setIncoming] = useState(false),
    [talking, setTalking] = useState(false),
    [muted, setMuted] = useState(false);
  async function connect() {
    try {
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
          "Für dein Konto ist noch kein persönlicher SIP-Arbeitsplatz eingerichtet.",
        );
      const phone = new SimpleUser(profile.websocket, {
        aor: profile.uri,
        media: {
          constraints: { audio: true, video: false },
          remote: { audio: audio.current! },
        },
        userAgentOptions: {
          authorizationUsername: profile.username,
          authorizationPassword: profile.password,
          logLevel: "error",
          sessionDescriptionHandlerFactoryOptions: {
            peerConnectionConfiguration: { iceServers: profile.ice_servers },
          },
        },
        delegate: {
          onRegistered: () => setRegistered(true),
          onUnregistered: () => setRegistered(false),
          onServerDisconnect: () => setRegistered(false),
          onCallReceived: () => setIncoming(true),
          onCallAnswered: () => {
            setIncoming(false);
            setTalking(true);
          },
          onCallHangup: () => {
            setIncoming(false);
            setTalking(false);
          },
        },
      });
      user.current = phone;
      await phone.connect();
      await phone.register();
    } catch (error) {
      onError((error as Error).message);
    }
  }
  async function act(action: () => Promise<unknown>) {
    try {
      await action();
    } catch (error) {
      onError((error as Error).message);
    }
  }
  return (
    <>
      <audio ref={audio} autoPlay />
      <Stack direction="row" spacing={1} alignItems="center">
        <Button
          size="small"
          variant={registered ? "outlined" : "contained"}
          startIcon={<PhoneOutlined />}
          onClick={() =>
            registered
              ? act(async () => {
                  await user.current?.unregister();
                  await user.current?.disconnect();
                  setRegistered(false);
                })
              : connect()
          }
        >
          {registered ? "Telefon bereit" : "Telefon verbinden"}
        </Button>
        {talking && (
          <>
            <Button
              size="small"
              onClick={() => {
                if (muted) user.current?.unmute();
                else user.current?.mute();
                setMuted(!muted);
              }}
            >
              {muted ? "Mikrofon an" : "Stumm"}
            </Button>
            <Button
              color="error"
              size="small"
              onClick={() => act(() => user.current!.hangup())}
            >
              Auflegen
            </Button>
          </>
        )}
      </Stack>
      <Dialog open={incoming}>
        <DialogTitle>Eingehendes Gespräch</DialogTitle>
        <DialogContent>
          <Alert severity="info">
            Headset prüfen und Gespräch ausdrücklich annehmen.
          </Alert>
        </DialogContent>
        <DialogActions>
          <Button
            color="error"
            onClick={() =>
              act(async () => {
                await user.current?.decline();
                setIncoming(false);
              })
            }
          >
            Ablehnen
          </Button>
          <Button
            variant="contained"
            onClick={() => act(() => user.current!.answer())}
          >
            Gespräch annehmen
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
