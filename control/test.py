"""End-to-end check: control software -> UDP -> hub logic -> 100 simulated boards running the real link code."""
import sim
from soundnet import HubLink, C_IDENT, C_SAVE, encode
net = sim.start(1); S = net.sim[0]; h = net.hubs["zone-1"]
get = lambda s, i, p: S[s].L.chain_get(S[s].b, i, p)
assert net.ids()[0] == "zone-1/1/1" and len(net.ids()) == 100, "counts boards"
assert net.set("trim", 6, ["zone-1/2/14"]) == [] and get(1, 13, 4) == 12, "sets one board"
assert sum(get(s, i, 4) != 0 for s in range(4) for i in range(25)) == 1, "leaves the others alone"
assert net.set("trim", -7.5, ["zone-1/2/25", "zone-1/4/1"]) == [] and get(1, 24, 4) == -15 and get(3, 0, 4) == -15 and get(1, 13, 4) == 12
assert net.set("floor", 60) == [] and all(get(s, i, 0) == 60 for s in range(4) for i in range(25)), "sets all"
assert net.set("fade", 400) == [] and get(0, 0, 2) == 400
for bad in (("trim", 50), ("floor", 0)):
    try: encode(*bad); raise SystemExit("accepted " + str(bad))
    except ValueError: pass
net.command(C_IDENT, b"\1", ["zone-1/3/7"]); p = h.poll()
assert [i for s in p for i, b in enumerate(s[1]) if b[2] & 2] == [6], "flashes one board"
assert net.command(C_SAVE) == []
S[0].hit = 5; before = get(0, 3, 0)
assert net.set("floor", 70, ["zone-1/1/4"]) == ["zone-1/1/4"] and get(0, 3, 0) == before, "damaged frame changes nothing past the damage"
S[0].hit = -1; assert net.push() == [] and get(0, 3, 0) == 70, "stored settings can be sent again"
r = net.record(); assert len(r) == 100 and all(len(v) == 64 for v in r.values())
first = lambda b: next(k for k, v in enumerate(r[b]) if v > 60) * 1.638
near, far = first("zone-1/1/1"), first("zone-1/4/13")
want = (sim.math.dist(net.position("zone-1/1/1"), net.position("zone-1/4/13"))) / .343
assert abs(far - near - want) < 3.5, (near, far, want)

# Three hubs whose clocks disagree, with up to 6 ms of random Wi-Fi delay, must still start together.
n3, starts = sim.start(3), []
for k, H in enumerate(n3.logic):
    H.jitter = .006
    H.trigger = lambda t0, k=k, go=H.trigger: (starts.append((t0 - k * 400000000) % sim.hublib.WRAP), go(t0))
spread = 0
for _ in range(3):
    starts.clear(); assert len(n3.record()) == 300; spread = max(spread, max(starts) - min(starts))
assert spread < 1640, f"hubs start {spread} us apart"
print(f"three hubs started within {spread} us of each other")
S[2].cut = 9; p = h.poll()
assert p[2][0] == 1 and p[1][0] == 0 and "before board 10:" in net.fault(h, 2), net.fault(h, 2)
for n in range(1, 65):
    s = sim.Strand(S[0].L, n, 0, 0); f = sim.hublib.frame(0); q = s.send(f, 0); assert q[1] == n and sim.hublib.crc8(q[:-1]) == q[-1]
print("control, hub and link tests passed")
