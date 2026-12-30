#!/usr/bin/env python3
"""Control a net of Sound LED boards through its hubs. Needs only Python 3.9 or later.

  soundnet.py serve [--sim]          web page with a live map: click boards, move sliders
  soundnet.py status                 list hubs, strands, faults and supply voltages
  soundnet.py set trim 6 [ID ...]    change a setting on some boards, or on all
  soundnet.py cal 80 [ID ...]        calibrate to an 80 dB sound playing now
  soundnet.py ident ID ...           flash boards to find them
  soundnet.py record out.csv         record 105 ms of levels on every board at once
  soundnet.py save                   keep settings through a power cut

A board's ID is hub/strand/position, such as zone-1/2/14. Settings: trim (dB, + is more sensitive), floor (dB), range (dB),
fade (dB per second), max (0-255 brightness limit).
"""
import argparse, csv, json, os, socket, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hub", "firmware"))
from hub import PORT, WRAP, frame, NO_REPLY  # noqa: E402

C_SAVE, C_CAL, C_IDENT, C_SETS, C_BURST, BURST = 0x02, 0x03, 0x04, 0x81, 0x41, 64
BLOCK_MS = 32 / 19.531
PARAM = {"floor": (0, 1, 30, 110), "range": (1, 1, 6, 80), "fade": (2, 0.25, 4, 1020), "max": (3, 1, 0, 255), "trim": (4, 2, -40, 40)}
DEFAULT = {"floor": 50, "range": 50, "fade": 200, "max": 255, "trim": 0}


def encode(param, value):
    p, scale, lo, hi = PARAM[param]
    if not lo <= value <= hi:
        raise ValueError(f"{param} must be from {lo} to {hi}")
    return bytes((p, round(value * scale) & 255))


class HubLink:
    def __init__(self, name, addr, strands):
        self.name, self.addr, self.strands = name, addr, strands
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.lock, self.seq = threading.Lock(), 0
        self.count = [0] * strands

    def ask(self, op, strand=0, data=b"", timeout=1.0, tries=3):
        with self.lock:
            for _ in range(tries):
                self.seq = (self.seq + 1) & 255
                self.sock.sendto(bytes((0x53, 0x4E, 1, self.seq, ord(op), strand)) + data, self.addr)
                end = time.time() + timeout
                while (left := end - time.time()) > 0:
                    self.sock.settimeout(left)
                    try:
                        r = self.sock.recv(1500)
                    except (TimeoutError, ConnectionError):
                        break
                    if len(r) >= 7 and r[3] == self.seq and r[4] == ord(op):
                        return r[6], r[7:]
        return NO_REPLY, b""

    def send(self, strand, cmd, dst, data=b""):
        for _ in range(3):
            st, r = self.ask("X", strand, frame(cmd, dst, data))
            if st == 0:
                return r
        return None

    def clock_offset(self):
        """Hub clock minus ours, in microseconds. The fastest of several exchanges has the least Wi-Fi delay in it."""
        best = None
        for _ in range(12):
            a = time.perf_counter_ns() // 1000
            st, r = self.ask("C", timeout=0.1, tries=1)
            b = time.perf_counter_ns() // 1000
            if st == 0 and (best is None or b - a < best[0]):
                best = b - a, int.from_bytes(r, "little") - (a + b) // 2
        return best and best[1]

    def record_at(self, start_us):
        off = self.clock_offset()
        return off is not None and self.ask("T", 0, ((start_us + off) % WRAP).to_bytes(4, "little"), tries=1)[0] == 0

    def poll(self):
        """[(status, [(dB, volts, flags), ...]), ...] for each strand, or None if the hub is silent."""
        st, d = self.ask("P")
        if st or not d:
            return None
        out, i = [], 0
        for s in range(self.strands):
            st, n = d[i], d[i + 1]
            out.append((st, [(d[j] / 2, d[j + 1] / 10, d[j + 2]) for j in range(i + 2, i + 2 + 3 * n, 3)]))
            i += 2 + 3 * n
            if n:
                self.count[s] = n
        return out


class Net:
    def __init__(self, addrs=("255.255.255.255",), port=PORT, store=os.path.join(HERE, "net.json")):
        self.hubs, self.store = {}, store
        self.cfg = {"settings": {}, "positions": {}}
        if store and os.path.exists(store):
            self.cfg.update(json.load(open(store)))
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(0.3)
        for _ in range(3):
            for a in addrs:
                s.sendto(b"SN\x01\x00H\x00", (a, port))
            try:
                while True:
                    r, who = s.recvfrom(300)
                    if r[:3] == b"SN\x01" and len(r) > 8:
                        name = r[8:].decode()
                        self.hubs.setdefault(name, HubLink(name, who, r[7]))
            except TimeoutError:
                pass
        s.close()
        self.each(HubLink.poll)

    def each(self, fn):
        hubs = [self.hubs[k] for k in sorted(self.hubs)]
        if not hubs:
            return {}
        with ThreadPoolExecutor(len(hubs)) as ex:
            return dict(zip((h.name for h in hubs), ex.map(fn, hubs)))

    def ids(self):
        return [f"{h}/{s + 1}/{i + 1}" for h in sorted(self.hubs) for s, n in enumerate(self.hubs[h].count) for i in range(n)]

    def find(self, bid):
        h, s, i = bid.rsplit("/", 2)
        return self.hubs[h], int(s) - 1, int(i) - 1

    def position(self, bid):
        """Metres. Default: strands are U-shaped loops, 13 boards down and the rest back up, hubs side by side."""
        if bid in self.cfg["positions"]:
            return self.cfg["positions"][bid]
        h, s, i = bid.rsplit("/", 2)
        z, s, i = sorted(self.hubs).index(h), int(s) - 1, int(i) - 1
        return [z * 4 + s + (0.5 if i > 12 else 0), 0.5 * (i if i <= 12 else 25 - i)]

    def keep(self):
        if self.store:
            tmp = self.store + ".tmp"
            with open(tmp, "w") as f:
                json.dump(self.cfg, f, indent=1)
            os.replace(tmp, self.store)

    def set(self, param, value, ids=None):
        """Sets a value on the given boards. Returns the ids that did not confirm."""
        encode(param, value)
        for b in ids or self.ids():
            self.cfg["settings"].setdefault(b, {})[param] = value
        self.keep()
        return self.push([param], ids)

    def push(self, params=PARAM, ids=None):
        """Sends stored settings, one frame per strand and setting. Boards not named get their stored value again."""
        jobs = sorted({b.rsplit("/", 1)[0] for b in ids or self.ids()})
        bad = []
        for j in jobs:
            h, s, _ = self.find(j + "/1")
            for p in params:
                data = b"".join(encode(p, self.cfg["settings"].get(f"{j}/{i + 1}", {}).get(p, DEFAULT[p])) for i in range(h.count[s]))
                if h.send(s, C_SETS, 2, data) is None:
                    bad += [b for b in (ids or self.ids()) if b.startswith(j + "/")]
        return sorted(set(bad))

    def command(self, cmd, data=b"", ids=None):
        bad = []
        if ids is None:
            for h in self.hubs.values():
                bad += [f"{h.name}/{s + 1}" for s in range(h.strands) if h.count[s] and h.send(s, cmd, 0xFF, data) is None]
        else:
            for b in ids:
                h, s, i = self.find(b)
                if h.send(s, cmd, i, data) is None:
                    bad.append(b)
        return bad

    def record(self, lead_ms=1500):
        """Levels in dB: {id: [64 values, 1.64 ms apart]}, all boards starting together."""
        start = time.perf_counter_ns() // 1000 + lead_ms * 1000
        ready = self.each(lambda h: h.record_at(start))
        time.sleep(max(0, start / 1e6 - time.perf_counter()) + BURST * BLOCK_MS / 1000 + 0.05)

        def read(h):
            out = {}
            if not ready[h.name]:
                return out
            for s in range(h.strands):
                for i in range(h.count[s]):
                    r = h.send(s, C_BURST, i, bytes(BURST))
                    if r:
                        out[f"{h.name}/{s + 1}/{i + 1}"] = [v / 2 for v in r[4:-1]]
            return out
        return {k: v for d in self.each(read).values() for k, v in d.items()}

    def fault(self, h, s, expect=25):
        """Where a silent strand is broken, in words."""
        st, r = h.ask("L", s, timeout=3.5, tries=1)
        if st or len(r) != 5 or r[0] != 0x0F:
            return "no data and no report: check the strand's fuse, power and the wire from its last board"
        k = r[1]
        return f"data stops before board {expect - k + 1}: check that board, the one before it, and the wire between them"


def serve(net, port):
    state, lock = {"boards": {}, "faults": []}, threading.Lock()

    def watch():
        while True:
            t, seen, faults = time.time(), {}, []
            for name, p in net.each(HubLink.poll).items():
                if p is None:
                    faults.append(f"{name}: hub not answering")
                    continue
                for s, (st, bs) in enumerate(p):
                    if st:
                        faults.append(f"{name}/{s + 1}: strand not answering")
                    for i, (db, v, fl) in enumerate(bs):
                        seen[f"{name}/{s + 1}/{i + 1}"] = (db, v, fl)
            with lock:
                state["boards"], state["faults"] = seen, faults
            time.sleep(max(0.02, 0.15 - (time.time() - t)))
    threading.Thread(target=watch, daemon=True).start()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def reply(self, body, kind="application/json", code=200):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                return self.reply(open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
            if self.path == "/state":
                with lock:
                    b, f = dict(state["boards"]), list(state["faults"])
                return self.reply({"faults": f, "boards": {k: [*net.position(k), *v, {**DEFAULT, **net.cfg["settings"].get(k, {})}] for k, v in b.items()}})
            self.reply({"error": "not found"}, code=404)

        def do_POST(self):
            try:
                # Browsers send this type only from our own page, so other sites cannot change settings.
                if self.headers.get("Content-Type") != "application/json":
                    return self.reply({"error": "send JSON"}, code=415)
                q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                ids = q.get("ids") or None
                if self.path == "/set": r = net.set(q["param"], float(q["value"]), ids)
                elif self.path == "/ident": r = net.command(C_IDENT, bytes((1 if q["on"] else 0,)), ids)
                elif self.path == "/cal": r = net.command(C_CAL, bytes((int(q["db"]),)), ids)
                elif self.path == "/save": r = net.command(C_SAVE)
                elif self.path == "/record": return self.reply({"step_ms": BLOCK_MS, "levels": net.record()})
                else: return self.reply({"error": "not found"}, code=404)
                self.reply({"failed": r})
            except (KeyError, ValueError, TypeError) as e:
                self.reply({"error": str(e)}, code=400)
    print(f"open http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("serve", "status", "set", "cal", "ident", "record", "save", "push"))
    a.add_argument("args", nargs="*")
    a.add_argument("--hub", action="append", help="hub address, if broadcasts do not reach it")
    a.add_argument("--port", type=int, default=8080, help="web page port")
    a.add_argument("--sim", action="store_true", help="use simulated boards")
    o = a.parse_args()
    if o.sim:
        import sim
        net = sim.start(4 if o.do == "serve" else 1)
    else:
        net = Net(o.hub or ("255.255.255.255",))
    if not net.hubs:
        sys.exit("no hubs found: check the Wi-Fi network, or name one with --hub ADDRESS")
    bad = []
    if o.do == "serve": serve(net, o.port)
    elif o.do == "status":
        for name, p in net.each(HubLink.poll).items():
            for s, (st, b) in enumerate(p or []):
                print(f"{name}/{s + 1}:", f"{len(b)} boards, lowest supply {min(v for _, v, _ in b):.1f} V, {sum(f & 1 for *_, f in b)} calibrated"
                      if b else net.fault(net.hubs[name], s))
    elif o.do == "set": bad = net.set(o.args[0], float(o.args[1]), o.args[2:] or None)
    elif o.do == "push": bad = net.push()
    elif o.do == "cal": bad = net.command(C_CAL, bytes((int(o.args[0]),)), o.args[1:] or None)
    elif o.do == "ident": net.command(C_IDENT, b"\0"); bad = net.command(C_IDENT, b"\1", o.args) if o.args else []
    elif o.do == "save": bad = net.command(C_SAVE)
    elif o.do == "record":
        d = net.record()
        with open(o.args[0], "w", newline="") as f:
            w = csv.writer(f); w.writerow(["id", "x_m", "y_m"] + [f"{k * BLOCK_MS:.2f} ms" for k in range(BURST)])
            w.writerows([k, *net.position(k), *v] for k, v in d.items())
        print(f"{len(d)} of {len(net.ids())} boards recorded")
    if bad: sys.exit("no confirmation from: " + " ".join(bad))


if __name__ == "__main__":
    main()
