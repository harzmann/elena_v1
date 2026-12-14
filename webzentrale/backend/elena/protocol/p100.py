"""P100 laboratory profile. Type 1 alarm, 2 fault, 3 checking call."""

DIGITS = "0123456789ABCD*#"


def encode(kind, data):
    if not 0 <= kind <= 15 or len(data) > 15 or any(c not in DIGITS for c in data):
        raise ValueError("P100-Wertebereich ungültig")
    total = kind + len(data) + sum(DIGITS.index(c) for c in data)
    return DIGITS[kind] + DIGITS[len(data)] + data + DIGITS[total >> 4] + DIGITS[total & 15]


# Envelope checks precede the elevator identity check.
# Length and checksum must agree with the whole received frame.
# Even checksum-valid tone symbols cannot become a decimal lift identity.
# No alarm or check call borrows the fault frame's extra three digits.
# Accepted identities retain their leading zeroes.
def decode(raw):
    if len(raw) < 4 or any(c not in DIGITS for c in raw):
        raise ValueError("Ungültige P100-Zeichen")
    kind, length = DIGITS.index(raw[0]), DIGITS.index(raw[1])
    if len(raw) != length + 4 or encode(kind, raw[2:-2]) != raw:
        raise ValueError("Ungültige P100-Länge oder Prüfsumme")
    data = raw[2:-2]
    if kind not in (1, 2, 3) or len(data) != (11 if kind == 2 else 8) or not data.isascii() or not data.isdecimal():
        raise ValueError("Nicht unterstütztes P100-Telegramm")
    return {"kind": kind, "lift_id": data[:8], "failure_code": data[8:] if kind == 2 else None}


class Collector:
    def __init__(self):
        self.raw, self.last_at = "", 0

    def digit(self, digit, at):
        if digit not in DIGITS:
            return None
        if at - self.last_at > 1:
            self.raw = ""
        self.last_at = at
        if not self.raw and digit not in "123":
            return None
        self.raw += digit
        if len(self.raw) >= 2 and len(self.raw) == DIGITS.index(self.raw[1]) + 4:
            result, self.raw = self.raw, ""
            return result
        if len(self.raw) > 19:
            self.raw = ""
        return None
