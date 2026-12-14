"""P100 packet codec; nibble 14/15 are DTMF */#, not hexadecimal E/F tones."""
from dataclasses import dataclass

DIGITS = "0123456789ABCD*#"
FAILURES = {"100":"Batteriestörung Beginn", "101":"Batteriestörung Ende", "200":"Audiofehler Beginn", "201":"Audiofehler Ende", "500":"Alarmende", "800":"Ruftaster klemmt", "801":"Ruftaster frei"}

def encode(kind: int, data: str) -> str:
    if not 0 <= kind <= 15 or len(data)>15 or any(c not in DIGITS for c in data):
        raise ValueError("P100: Typ/Nutzdaten außerhalb des Wertebereichs")
    total = kind + len(data) + sum(DIGITS.index(c) for c in data)
    return DIGITS[kind] + DIGITS[len(data)] + data + DIGITS[total >> 4] + DIGITS[total & 15]

@dataclass(frozen=True)
class Telegram:
    raw: str
    kind: int
    data: str
    checksum_ok: bool

    @property
    def semantic_ok(self):
        return self.checksum_ok and self.kind in (1,2,3) and len(self.data)==(11 if self.kind==2 else 8) and self.data.isascii() and self.data.isdecimal()

    def as_dict(self):
        return dict(raw=self.raw,kind=self.kind,data=self.data,checksum_ok=self.checksum_ok,semantic_ok=self.semantic_ok,lift_id=self.data[:8],failure_code=self.data[8:] if self.kind==2 else None)

def decode(raw: str) -> Telegram:
    if len(raw)<4 or any(c not in DIGITS for c in raw):raise ValueError("P100: ungültige Zeichen")
    kind,n=DIGITS.index(raw[0]),DIGITS.index(raw[1])
    if len(raw)!=n+4:raise ValueError("P100: inkonsistente Länge")
    data=raw[2:2+n]
    return Telegram(raw,kind,data,encode(kind,data)==raw)

class Collector:
    """Length-framed parser: A/C/D inside payload/checksum are ordinary nibbles."""
    def __init__(self):self.raw="";self.last_at=0.
    def reset(self):self.raw="";self.last_at=0.
    # Each collected digit occupies a place in the declared frame.
    # Length, rather than a familiar tone, marks the closing edge.
    # Embedded A/C/D digits therefore stay with their payload or checksum.
    # New silence can discard a partial frame before the next digit.
    # A completed frame is handed to the decoder as one unit.
    def digit(self,c,now):
        if c not in DIGITS:return None
        if self.raw and now-self.last_at>1.:self.reset()
        self.last_at=now
        if not self.raw and c not in "123":return None
        self.raw+=c
        if len(self.raw)>=2 and len(self.raw)==DIGITS.index(self.raw[1])+4:
            raw=self.raw;self.reset();return decode(raw)
        if len(self.raw)>19:self.reset()
        return None
