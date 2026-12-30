"""Simulated hubs on 127.0.0.1. They run the real hub logic and the boards' real C link code; only wires, radio and sound are fake."""
import ctypes, math, os, random, socket, subprocess, sys, tempfile, threading, time
from soundnet import Net, HERE
import hub as hublib



def lib():
    d = tempfile.mkdtemp(); so = os.path.join(d, "chain.so")
    subprocess.run(["cc", "-shared", "-fPIC", "-O2", "-w", "-o", so, os.path.join(HERE, "..", "light", "firmware", "chain_sim.c")], check=True)
    L = ctypes.CDLL(so); L.chain_new.restype = ctypes.c_void_p
    for f in ("chain_send", "chain_status", "chain_burst", "chain_arm", "chain_get"):
        getattr(L, f).argtypes = {"chain_send": [ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_int],
                                  "chain_status": [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint8, ctypes.c_uint8], "chain_burst": [ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p],
                                  "chain_arm": [ctypes.c_void_p, ctypes.c_int], "chain_get": [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]}[f]
    return L


def murmur(x, y, t):
    """Someone talking while walking around, over background noise."""
    sx, sy = 6 + 5 * math.sin(t * .3), 3 + 2.5 * math.sin(t * .47)
    return 10 * math.log10(10 ** (76 + 6 * math.sin(t * 9)) ** .1 / (.3 + (x - sx) ** 2 + (y - sy) ** 2) + 10 ** 4.6)


def clap(x, y, ms):
    """A clap at the top left, and its echo from a wall 6 m beyond the right-hand side."""
    p = 10 ** 4.6
    for sx, loss in ((0, 0), (44, 6)):
        d = math.hypot(x - sx, y) + .3; late = ms - 5 - d / .343
        if late >= 0: p += 10 ** ((104 - loss - 20 * math.log10(d) - late * 1.1) / 10)
    return 10 * math.log10(p)


class Strand:
    def __init__(self, L, n, hub, s):
        self.L, self.n, self.b = L, n, L.chain_new(n)
        self.cut = self.hit = -1
        self.xy = [(hub * 4 + s + (.5 if i > 12 else 0), .5 * (i if i <= 12 else 25 - i)) for i in range(n)]

    def send(self, f, ms):
        for i, (x, y) in enumerate(self.xy):
            self.L.chain_status(self.b, i, min(254, round(2 * murmur(x, y, time.time()))), 118 - i // 8)
        out = ctypes.create_string_buffer(300)
        n = self.L.chain_send(self.b, self.n, f, len(f), out, self.cut, self.hit)
        for i, (x, y) in enumerate(self.xy):
            if self.L.chain_arm(self.b, i):
                self.L.chain_burst(self.b, i, bytes(min(254, round(2 * clap(x, y, k * 1.638))) for k in range(64)))
        return out.raw[:n]

    def listen(self, ms):
        if self.cut < 0: return b""
        f = hublib.frame(0x0F); f = bytes((0x0F, self.n - self.cut)) + f[2:4]
        return f + bytes((hublib.crc8(f),))


def start(hubs=1, boards=25, store=None):
    L, strands, addrs, logic = lib(), [], [], []
    for h in range(hubs):
        st = [Strand(L, boards, h, s) for s in range(4)]; strands.append(st)
        H = hublib.Hub(f"zone-{h + 1}", st, lambda h=h: (time.perf_counter_ns() // 1000 + h * 400000000) % hublib.WRAP); logic.append(H); H.jitter = 0
        sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sk.bind(("127.0.0.1", 0)); addrs.append(sk.getsockname())

        def loop(H=H, sk=sk):
            while True:
                p, who = sk.recvfrom(300); time.sleep(random.random() * H.jitter); r = H.handle(p)
                if r: sk.sendto(r, who)
        threading.Thread(target=loop, daemon=True).start()
    net = Net((), store=store)
    from soundnet import HubLink
    for h in range(hubs):
        net.hubs[f"zone-{h + 1}"] = HubLink(f"zone-{h + 1}", addrs[h], 4)
    net.each(HubLink.poll)
    net.sim, net.logic = strands, logic
    return net
