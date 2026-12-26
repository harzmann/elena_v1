// Copyright (c) 2026 Jörg Harzmann. Explicit local audio checks; device changes never terminate an emergency call.
import { useEffect, useRef, useState, type RefObject } from "react";
import type { SessionDescriptionHandler } from "sip.js/lib/platform/web";

export type AudioIssue =
  | "none"
  | "untested"
  | "permission_denied"
  | "missing_device"
  | "output_error"
  | "device_changed";
type SinkContext = AudioContext & { setSinkId?: (id: string) => Promise<void> };
const saved = (key: string) => {
  try {
    return localStorage.getItem(key) || "";
  } catch {
    return "";
  }
};

export function useAudioWorkplace(remote: RefObject<HTMLAudioElement | null>) {
  const [connectionState,setConnectionState]=useState<RTCPeerConnectionState>("new");
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]),
    [input, setInput] = useState(() => saved("elena-audio-input")),
    [output, setOutput] = useState(() => saved("elena-audio-output")),
    [permission, setPermission] = useState("prompt"),
    [issue, setIssue] = useState<AudioIssue>("untested"),
    [error, setError] = useState(""),
    [micConfirmed, setMicConfirmed] = useState(false),
    [outputConfirmed, setOutputConfirmed] = useState(false),
    [testing, setTesting] = useState(false),
    [level, setLevel] = useState(0),
    [peak, setPeak] = useState(0),
    [busy, setBusy] = useState(false);
  const inputRef = useRef(input),
    outputRef = useRef(output),
    context = useRef<SinkContext | undefined>(undefined),
    preview = useRef<MediaStream | undefined>(undefined),
    previewGeneration = useRef(0),
    previewSource = useRef<MediaStreamAudioSourceNode | undefined>(undefined),
    previewAnalyser = useRef<AnalyserNode | undefined>(undefined),
    frame = useRef<number | undefined>(undefined),
    timeout = useRef<ReturnType<typeof setTimeout> | undefined>(undefined),
    handler = useRef<SessionDescriptionHandler | undefined>(undefined),
    callStream = useRef<MediaStream | undefined>(undefined);
  inputRef.current = input;
  outputRef.current = output;
  const problem = (failure: unknown) => {
    const e = failure as Error;
    setError(e.message);
    setIssue(
      e.name === "NotAllowedError" || e.name === "SecurityError"
        ? "permission_denied"
        : e.name === "NotFoundError" ||
            e.name === "NotReadableError" ||
            e.name === "OverconstrainedError"
          ? "missing_device"
          : "output_error",
    );
    if (e.name === "NotAllowedError") setPermission("denied");
  };
  async function refresh() {
    if (navigator.mediaDevices?.enumerateDevices)
      setDevices(await navigator.mediaDevices.enumerateDevices());
  }
  function stopPreview() {
    previewGeneration.current++;
    previewSource.current?.disconnect();
    previewAnalyser.current?.disconnect();
    previewSource.current = undefined;
    previewAnalyser.current = undefined;
    if (frame.current) cancelAnimationFrame(frame.current);
    if (timeout.current) clearTimeout(timeout.current);
    preview.current?.getTracks().forEach((track) => track.stop());
    preview.current = undefined;
    setTesting(false);
    setLevel(0);
  }
  async function audioContext() {
    if (!context.current) {
      context.current = new AudioContext();
      const current = context.current;
      current.onstatechange = () => {
        if (current.state === "suspended") {
          setOutputConfirmed(false);
          setIssue("output_error");
          setError("Audioausgabe ist angehalten. Testton erneut freigeben.");
        }
      };
    }
    await context.current.resume();
    if (context.current.setSinkId)
      await context.current.setSinkId(outputRef.current);
    else if (outputRef.current)
      throw new Error(
        "Die gezielte Audioausgabe wird von diesem Browser nicht unterstützt. Standardausgabe über Windows auswählen.",
      );
    return context.current;
  }
  async function routeOutput() {
    const audio = remote.current;
    if (!audio) return;
    if (typeof audio.setSinkId === "function")
      await audio.setSinkId(outputRef.current);
    else if (outputRef.current)
      throw new Error(
        "Die gezielte Audioausgabe wird von diesem Browser nicht unterstützt. Standardausgabe über Windows auswählen.",
      );
    if (context.current?.setSinkId)
      await context.current.setSinkId(outputRef.current);
    else if (context.current && outputRef.current)
      throw new Error(
        "Klingeltonausgabe kann nicht auf das ausgewählte Gerät geschaltet werden.",
      );
  }
  async function capture() {
    if (!navigator.mediaDevices?.getUserMedia)
      throw new Error(
        "Mikrofonzugriff benötigt einen unterstützten Browser und HTTPS.",
      );
    return navigator.mediaDevices.getUserMedia({
      video: false,
      audio: {
        ...(inputRef.current ? { deviceId: { exact: inputRef.current } } : {}),
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });
  }
  async function startTest() {
    setBusy(true);
    setError("");
    setMicConfirmed(false);
    setPeak(0);
    stopPreview();
    const generation = previewGeneration.current;
    try {
      const ctx = await audioContext();
      const stream = await capture();
      if (generation !== previewGeneration.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      preview.current = stream;
      setPermission("granted");
      await refresh();
      await routeOutput();
      if (generation !== previewGeneration.current) return;
      setIssue("untested");
      const source = ctx.createMediaStreamSource(stream),
        analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);
      previewSource.current = source;
      previewAnalyser.current = analyser;
      setTesting(true);
      const samples = new Uint8Array(analyser.fftSize);
      const meter = () => {
        analyser.getByteTimeDomainData(samples);
        const rms = Math.sqrt(
          samples.reduce((sum, value) => sum + ((value - 128) / 128) ** 2, 0) /
            samples.length,
        );
        const value = Math.min(100, Math.round(rms * 400));
        setLevel(value);
        setPeak((old) => Math.max(old, value));
        frame.current = requestAnimationFrame(meter);
      };
      meter();
      timeout.current = setTimeout(stopPreview, 20000);
    } catch (e) {
      problem(e);
      stopPreview();
    } finally {
      setBusy(false);
    }
  }
  async function tone() {
    setBusy(true);
    setOutputConfirmed(false);
    setError("");
    try {
      await routeOutput();
      const ctx = await audioContext();
      const oscillator = ctx.createOscillator(),
        gain = ctx.createGain();
      oscillator.frequency.value = 660;
      gain.gain.setValueAtTime(0, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.08, ctx.currentTime + 0.03);
      gain.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.6);
      oscillator.connect(gain);
      gain.connect(ctx.destination);
      oscillator.onended = () => {
        oscillator.disconnect();
        gain.disconnect();
      };
      oscillator.start();
      oscillator.stop(ctx.currentTime + 0.65);
      return true;
    } catch (e) {
      problem(e);
      return false;
    } finally {
      setBusy(false);
    }
  }
  async function ring() {
    try {
      const ctx = context.current;
      if (!ctx || ctx.state !== "running") return;
      const oscillator = ctx.createOscillator(),
        gain = ctx.createGain();
      oscillator.frequency.value = 660;
      gain.gain.setValueAtTime(0, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.06, ctx.currentTime + 0.02);
      gain.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.3);
      oscillator.connect(gain);
      gain.connect(ctx.destination);
      oscillator.onended = () => {
        oscillator.disconnect();
        gain.disconnect();
      };
      oscillator.start();
      oscillator.stop(ctx.currentTime + 0.35);
    } catch (e) {
      problem(e);
    }
  }
  async function switchInput(id: string) {
    setBusy(true);
    setError("");
    stopPreview();
    const previous = inputRef.current;
    inputRef.current = id;
    try {
      const pc = handler.current?.peerConnection;
      const sender = pc
        ?.getSenders()
        .find((sender) => sender.track?.kind === "audio");
      if (sender) {
        const stream = await capture();
        const track = stream.getAudioTracks()[0];
        track.enabled = sender.track?.enabled ?? true;
        try {
          await sender.replaceTrack(track);
        } catch (e) {
          stream.getTracks().forEach((t) => t.stop());
          throw e;
        }
        const local = handler.current!.localMediaStream;
        local.getAudioTracks().forEach((old) => {
          local.removeTrack(old);
          old.stop();
        });
        local.addTrack(track);
        callStream.current = local;
        watchCallTrack(track);
      }
      setInput(id);
      try {
        localStorage.setItem("elena-audio-input", id);
      } catch {
        /* Browser preference storage is optional. */
      }
      setMicConfirmed(false);
      setPeak(0);
      setIssue("untested");
    } catch (e) {
      inputRef.current = previous;
      problem(e);
    } finally {
      setBusy(false);
    }
  }
  async function switchOutput(id: string) {
    setBusy(true);
    setError("");
    const previous = outputRef.current;
    outputRef.current = id;
    try {
      await routeOutput();
      setOutput(id);
      try {
        localStorage.setItem("elena-audio-output", id);
      } catch {
        /* Browser preference storage is optional. */
      }
      setOutputConfirmed(false);
      setIssue("untested");
    } catch (e) {
      outputRef.current = previous;
      problem(e);
    } finally {
      setBusy(false);
    }
  }
  function watchCallTrack(track: MediaStreamTrack) {
    track.addEventListener(
      "ended",
      () => {
        if (callStream.current?.getAudioTracks().includes(track)) {
          setIssue("missing_device");
          setMicConfirmed(false);
        }
      },
      { once: true },
    );
  }
  async function captureForCall(
    constraints: MediaStreamConstraints,
    sdh: SessionDescriptionHandler,
  ) {
    if (!constraints.audio) return new MediaStream();
    let stream: MediaStream | undefined;
    try {
      stream = await capture();
      handler.current = sdh;
      const pc=sdh.peerConnection;
      const changed=()=>{if(handler.current===sdh)setConnectionState(pc?.connectionState||"new");};
      pc?.addEventListener("connectionstatechange",changed);changed();
      callStream.current = stream;
      setPermission("granted");
      stream.getAudioTracks().forEach(watchCallTrack);
      await routeOutput();
      return stream;
    } catch (e) {
      stream?.getTracks().forEach((track) => track.stop());
      handler.current = undefined;
      callStream.current = undefined;
      problem(e);
      throw e;
    }
  }
  function confirmMic(value: boolean) {
    setMicConfirmed(value);
    if (value && outputConfirmed) setIssue("none");
  }
  function confirmOutput(value: boolean) {
    setOutputConfirmed(value);
    if (value && micConfirmed) setIssue("none");
  }
  useEffect(() => {
    void refresh().catch(problem);
    let status: PermissionStatus | undefined;
    const changed = () => {
      setIssue("device_changed");
      setMicConfirmed(false);
      setOutputConfirmed(false);
      setPeak(0);
      stopPreview();
      void refresh().catch(problem);
    };
    navigator.mediaDevices?.addEventListener("devicechange", changed);
    void navigator.permissions
      ?.query({ name: "microphone" as PermissionName })
      .then((value) => {
        status = value;
        setPermission(value.state);
        value.onchange = () => {
          setPermission(value.state);
          if (value.state === "denied") {
            setIssue("permission_denied");
            setMicConfirmed(false);
          }
        };
      })
      .catch(() => {});
    return () => {
      navigator.mediaDevices?.removeEventListener("devicechange", changed);
      if (status) status.onchange = null;
      stopPreview();
      void context.current?.close();
    };
  }, []);
  const ready =
    micConfirmed &&
    outputConfirmed &&
    permission === "granted" &&
    issue === "none";
  return {
    connectionState,
    devices,
    input,
    output,
    permission,
    issue: issue === "none" && !ready ? "untested" : issue,
    error,
    testing,
    level,
    peak,
    busy,
    ready,
    microphoneReady:
      micConfirmed &&
      permission === "granted" &&
      issue !== "missing_device" &&
      issue !== "permission_denied",
    outputReady: outputConfirmed && issue !== "output_error",
    startTest,
    stopPreview,
    tone,
    ring,
    switchInput,
    switchOutput,
    captureForCall,
    confirmMic,
    confirmOutput,
    wake: audioContext,
    routeOutput,
    endCall: () => {
      setConnectionState("closed");
      handler.current = undefined;
      callStream.current = undefined;
    },
    outputProblem: (failure: unknown) => {
      setOutputConfirmed(false);
      setIssue("output_error");
      setError((failure as Error).message);
    },
  };
}
export type AudioWorkplace = ReturnType<typeof useAudioWorkplace>;
