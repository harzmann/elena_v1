"""G.711 A-law, in-band DTMF and bounded RTP playout, no audioop dependency."""

import struct
from collections import deque
import numpy as np

RATE = 8000
FRAME = 160
KEYS = ("123A", "456B", "789C", "*0#D")
FREQS = np.array([697, 770, 852, 941, 1209, 1336, 1477, 1633])


def alaw_one(x):
    x = int(x) >> 3
    mask = 0xD5
    if x < 0:
        mask = 0x55
        x = -x - 1
    seg = next((i for i, v in enumerate((31, 63, 127, 255, 511, 1023, 2047, 4095)) if x <= v), 8)
    if seg == 8:
        return 0x7F ^ mask
    return ((seg << 4) | ((x >> (1 if seg < 2 else seg)) & 15)) ^ mask


def unalaw_one(x):
    x ^= 0x55
    seg = (x >> 4) & 7
    t = ((x & 15) << 4) + (0x108 if seg else 8)
    if seg > 1:
        t <<= seg - 1
    return t if x & 128 else -t


DECODE = np.array([unalaw_one(i) for i in range(256)], dtype=np.int16)


def encode_alaw(samples):
    return bytes(alaw_one(s) for s in samples)


def decode_alaw(payload):
    return DECODE[np.frombuffer(payload, dtype=np.uint8)]


class ToneStream:
    def __init__(self):
        self.pending = deque()
        self.current = np.zeros(0, dtype=np.int16)
        self.at = 0

    @property
    def busy(self):
        return self.at < len(self.current) or bool(self.pending)

    def clear(self):
        self.pending.clear()
        self.current = np.zeros(0, dtype=np.int16)
        self.at = 0

    def queue(self, text, tone_ms=100, gap_ms=100):
        for ch in text:
            try:
                r, c = next((r, c) for r, row in enumerate(KEYS) for c, k in enumerate(row) if k == ch)
            except StopIteration:
                raise ValueError("Ungültiger DTMF-Ton")
            t = np.arange(tone_ms * 8) / RATE
            sound = np.rint(4000 * (np.sin(2 * np.pi * FREQS[r] * t) + np.sin(2 * np.pi * FREQS[4 + c] * t))).astype(
                np.int16
            )
            self.pending.append(np.concatenate([sound, np.zeros(gap_ms * 8, dtype=np.int16)]))

    def render(self, n=FRAME):
        out = np.zeros(n, dtype=np.int16)
        at = 0
        while at < n:
            if self.at >= len(self.current):
                if not self.pending:
                    break
                self.current = self.pending.popleft()
                self.at = 0
            k = min(n - at, len(self.current) - self.at)
            out[at : at + k] = self.current[self.at : self.at + k]
            self.at += k
            at += k
        return out


class Dtmf:
    def __init__(self):
        self.buffer = np.zeros(0, dtype=np.float64)
        self.basis = np.exp(-2j * np.pi * FREQS[:, None] * np.arange(320) / RATE)
        self.candidate = None
        self.count = 0
        self.latched = False
        self.quiet = 0

    def feed(self, samples):
        self.buffer = np.concatenate([self.buffer, np.asarray(samples, dtype=np.float64)])
        found = []
        while len(self.buffer) >= 320:
            x = self.buffer[:320]
            self.buffer = self.buffer[80:]
            x = x - x.mean()
            e = float(x @ x)
            ch = None
            if e / 320 >= 2500:
                p = np.abs(self.basis @ x) ** 2
                r = int(p[:4].argmax())
                c = int(p[4:].argmax()) + 4
                rr = sorted(p[:4])[-2]
                cc = sorted(p[4:])[-2]
                twist = p[r] / max(1, p[c])
                if (
                    p[r] >= 3 * max(1, rr)
                    and p[c] >= 3 * max(1, cc)
                    and 0.25 <= twist <= 4
                    and (p[r] + p[c]) / (160 * e) >= 0.60
                ):
                    ch = KEYS[r][c - 4]
            if ch is None:
                self.candidate = None
                self.count = 0
                self.quiet += 1
                if self.quiet >= 2:
                    self.latched = False
                continue
            self.quiet = 0
            if ch != self.candidate:
                self.candidate = ch
                self.count = 1
            else:
                self.count += 1
            if self.count >= 2 and not self.latched:
                self.latched = True
                found.append(ch)
        return found


def rtp(samples, seq, stamp, ssrc):
    return struct.pack("!BBHII", 0x80, 8, seq & 65535, stamp & 0xFFFFFFFF, ssrc) + encode_alaw(samples)


def parse_rtp(data):
    if len(data) < 12 or data[0] >> 6 != 2:
        raise ValueError("RTP header")
    n = 12 + 4 * (data[0] & 15)
    if n > len(data):
        raise ValueError("RTP CSRC")
    if data[0] & 16:
        if n + 4 > len(data):
            raise ValueError("RTP extension")
        n += 4 + 4 * struct.unpack_from("!H", data, n + 2)[0]
    if n > len(data):
        raise ValueError("RTP extension length")
    end = len(data)
    if data[0] & 32:
        pad = data[-1]
        if not pad or pad > end - n:
            raise ValueError("RTP padding")
        end -= pad
    _, pt, seq, stamp, ssrc = struct.unpack_from("!BBHII", data)
    return pt & 127, seq, stamp, ssrc, data[n:end]


def delta16(a, b):
    return ((a - b + 32768) & 65535) - 32768


class Jitter:
    def __init__(self):
        self.packets = {}
        self.expected = None
        self.ssrc = None
        self.warm = 0
        self.lost = 0
        self.late = 0
        self.overflow = 0

    def push(self, packet):
        pt, seq, stamp, ssrc, data = parse_rtp(packet)
        if pt != 8 or len(data) != FRAME:
            return False
        if self.ssrc is None:
            self.ssrc = ssrc
            self.expected = seq
        if self.ssrc != ssrc:
            return False
        d = delta16(seq, self.expected)
        if self.warm >= 3 and d < 0:
            self.late += 1
            return False
        if not -8 <= d <= 32 or len(self.packets) >= 8:
            self.overflow += 1
            return False
        if self.warm < 3 and d < 0:
            self.expected = seq
        self.packets.setdefault(seq, decode_alaw(data))
        return True

    def pop(self):
        z = np.zeros(FRAME, dtype=np.int16)
        if self.expected is None:
            return z
        self.warm += 1
        if self.warm < 3:
            return z
        pcm = self.packets.pop(self.expected, None)
        self.expected = (self.expected + 1) & 65535
        if pcm is None:
            self.lost += 1
            return z
        return pcm


class AudioIO:
    """48 kHz Windows devices, FIR downsampling; no microphone opened until Start."""

    def __init__(self, input_device=None, output_device=None):
        self.rx = deque(maxlen=8)
        self.tx = deque(maxlen=8)
        self.stream = None
        self.input_device = input_device
        self.output_device = output_device
        taps = 63
        n = np.arange(taps) - (taps - 1) / 2
        self.fir = np.sinc(2 * (3400 / 48000) * n) * np.hamming(taps)
        self.fir /= self.fir.sum()
        self.hist = np.zeros(taps - 1)
        self.last = 0.0
        self.xruns = 0

    def start(self):
        import sounddevice as sd

        def callback(indata, outdata, frames, time, status):
            if status:
                self.xruns += 1
            x = np.frombuffer(indata, dtype="<i2").astype(np.float64)
            joined = np.concatenate([self.hist, x])
            self.hist = joined[-62:]
            filtered = np.convolve(joined, self.fir, mode="valid")[::6]
            if len(filtered) == FRAME:
                self.rx.append(np.clip(filtered, -32768, 32767).astype(np.int16))
            p = self.tx.popleft() if self.tx else np.zeros(FRAME, dtype=np.int16)
            # Continuous interpolation to 48 kHz; headset endpoint is speech-only.
            y = np.interp(np.arange(frames) / 6 - 1, np.arange(-1, FRAME), np.concatenate([[self.last], p]))
            self.last = float(p[-1])
            outdata[:] = np.clip(y, -32768, 32767).astype("<i2").tobytes()

        self.stream = sd.RawStream(
            samplerate=48000,
            blocksize=960,
            channels=1,
            dtype="int16",
            device=(self.input_device, self.output_device),
            callback=callback,
        )
        self.stream.start()

    def stop(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def microphone(self):
        return self.rx.popleft() if self.rx else np.zeros(FRAME, dtype=np.int16)

    def play(self, samples):
        self.tx.append(np.array(samples, dtype=np.int16, copy=True))
