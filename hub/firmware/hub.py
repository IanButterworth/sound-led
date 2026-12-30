"""Hub logic: UDP requests in, frames down the strands. No hardware access, so control/sim.py runs this same file.

Request:  'SN' 1 SEQ OP STRAND DATA...      Reply:  'SN' 1 SEQ OP STRAND STATUS DATA...
"""
PORT = 5005
BYTE_US = 191                   # 11 bits at 57600 baud
SAMPLE_US = 51.2
WRAP = 1 << 30                  # MicroPython's microsecond clock restarts from 0 here, about every 18 minutes
C_COUNT, C_TRIG, C_POLL = 0x00, 0x05, 0xC0
OK, NO_REPLY, BAD_REPLY, BAD_REQUEST = 0, 1, 2, 3


def crc8(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 7) & 255 if c & 128 else c << 1
    return c


def frame(cmd, dst=0xFE, data=b""):
    f = bytes((cmd, 0, dst, len(data))) + bytes(data)
    return f + bytes((crc8(f),))


class Hub:
    """strands: objects with send(frame, reply_ms) -> bytes and listen(ms) -> bytes. now_us: a running microsecond clock."""

    def __init__(self, name, strands, now_us):
        self.name, self.strands, self.now_us = name, strands, now_us
        self.count = [0] * len(strands)

    def transact(self, s, f):
        # The reply is the same length, delayed by one byte time per board; allow for up to 64 boards.
        r = self.strands[s].send(f, (len(f) + 64) * BYTE_US // 1000 + 10)
        if not r:
            self.count[s] = 0
            return NO_REPLY, b""
        if len(r) != len(f) or crc8(r[:-1]) != r[-1]:
            return BAD_REPLY, r
        self.count[s] = r[1]
        return OK, r

    def keepalive(self):
        for s in range(len(self.strands)):
            self.transact(s, frame(C_COUNT))

    def poll(self):
        out = b""
        for s in range(len(self.strands)):
            if not self.count[s]:
                self.transact(s, frame(C_COUNT))
            n = self.count[s]
            st, r = self.transact(s, frame(C_POLL, 3, bytes(3 * n))) if n else (NO_REPLY, b"")
            body = r[4:-1] if st == OK else b""
            out += bytes((st, len(body) // 3)) + body
        return out

    def until(self, t):
        return (t - self.now_us() + WRAP // 2) % WRAP - WRAP // 2

    def trigger(self, t0):
        # Strands are sent to one after another, so each is told how long is left until the shared start time.
        for s in range(len(self.strands)):
            n = self.count[s]
            left = max(0, int((self.until(t0) - (8 + n) * BYTE_US) / SAMPLE_US))
            self.transact(s, frame(C_TRIG, 0xFF, bytes((n, left & 255, left >> 8))))

    def handle(self, p):
        if len(p) < 6 or p[:3] != b"SN\x01":
            return None
        seq, op, s, data = p[3], p[4], p[5], p[6:]
        st, out = OK, b""
        if op == 0x48:                                      # H: who is there
            out = bytes((len(self.strands),)) + self.name.encode()
        elif op == 0x50:                                    # P: levels from every board
            out = self.poll()
        elif op == 0x43:                                    # C: read this hub's clock
            out = (self.now_us() % WRAP).to_bytes(4, "little")
        elif op == 0x54 and len(data) == 4:                 # T: start a recording at this time on the hub's clock
            t0 = int.from_bytes(data, "little")
            if self.until(t0) > 100000:
                self.trigger(t0)
            else:
                st = BAD_REQUEST                            # too late to reach every strand
        elif op == 0x58 and s < len(self.strands) and data:  # X: pass one frame to a strand
            st, out = self.transact(s, data)
        elif op == 0x4C and s < len(self.strands):          # L: listen for the first board after a break
            out = self.strands[s].listen(2600)
            st = OK if out else NO_REPLY
        else:
            st = BAD_REQUEST
        return bytes((0x53, 0x4E, 1, seq, op, s, st)) + out
