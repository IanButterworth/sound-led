"""Place, route and pour sound-led.kicad_pcb. Run with KiCad's python: make_pcb.py netlist"""
import sys, re, heapq, math, os, collections
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM, F_Cu, B_Cu
OUT = os.environ.get("OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sound-led.kicad_pcb")
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/"
W, H, G = 40, 10, 0.1
BCOST = float(os.environ.get("BCOST", 8))  # higher keeps the ground side more open
BACK = {"D3", "TP1", "TP2", "TP3", "TP4"}
TW, CLR, VIA, DRILL, EDGE = 0.25, 0.17, 0.6, 0.3, 0.4  # EDGE leaves room for V-cut panels
PLACE = {  # ref: x, y, rotation. Hangs by H1, so the LED is at the bottom tip with the mic just above it.
 "H1":(2.2,5,0), "J1":(6,5,0), "F1":(8.3,2.1,90), "D1":(11.0,1.35,180), "C1":(13.6,2.05,90), "R12":(10.4,3.25,0), "R13":(10.4,4.45,180),
 "U2":(9.3,7.9,0), "C2":(12.3,7.9,90), "Q1":(15.3,7.95,180), "R8":(14.3,4.6,180), "R9":(14.3,5.65,180), "R10":(16.4,3.2,90),
 "U3":(21,5,0), "C7":(18.6,1.35,0), "U1":(28.6,5,0), "R4":(28.4,1.0,0), "R5":(26.2,1.0,180), "C5":(28.4,2.2,180), "C8":(30.6,2.2,0), "R1":(31.0,1.0,0), "R3":(26.2,2.2,0),
 "C4":(30.8,7.8,180), "R7":(28.4,8.9,0), "R6":(28.4,7.8,180), "C6":(26.0,8.9,0), "C9":(26.0,7.8,180), "C3":(34.2,1.3,0),
 "MK1":(34.2,5,90), "D2":(38.1,5,90), "D3":(38.1,5,90), "TP1":(13,8.6,0), "TP2":(16,8.6,0), "TP3":(19,8.6,0), "TP4":(22,8.6,0)}
mm = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))
t = open(sys.argv[1]).read()
comps = {}
for c in re.split(r"\(comp\s", t[:t.index("(libparts")])[1:]:
    g = lambda p: re.search(p, c)[1]
    comps[g(r'\(ref "([^"]+)"')] = (g(r'\(value "([^"]+)"'), g(r'\(footprint "([^"]+)"'), re.findall(r'\(tstamps "([^"]+)"', c)[-1].split()[0],
        re.search(r'\(field\s*\(name "LCSC"\)\s*"([^"]+)"', c))
nets = {}
for n in re.split(r"\(net\s", t[t.index("(nets"):])[1:]:
    for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', n): nets[r, p] = re.search(r'\(name "([^"]*)"', n)[1]

if os.path.exists(OUT): os.remove(OUT)
b = pcbnew.NewBoard(OUT)
ds = b.GetDesignSettings()
ds.m_CopperEdgeClearance = FromMM(0.4); ds.m_MinClearance = FromMM(0.15); ds.m_TrackMinWidth = FromMM(0.2)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(FromMM(0.15)); nc.SetTrackWidth(FromMM(TW)); nc.SetViaDiameter(FromMM(VIA)); nc.SetViaDrill(FromMM(DRILL))
code = {}
for n in sorted(set(nets.values())):
    ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); code[n] = ni
assert set(PLACE) == set(comps), set(PLACE) ^ set(comps)
pads = []
for ref, (x, y, rot) in PLACE.items():
    v, fp, ts, lcsc = comps[ref]; lib, name = fp.split(":")
    f = pcbnew.FootprintLoad((LIB if lib != "sound-led" else os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/") + lib + ".pretty", name)
    f.SetFPID(pcbnew.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(v); f.SetPath(pcbnew.KIID_PATH("/" + ts))
    if lcsc: f.SetField("LCSC", lcsc[1]); f.GetField("LCSC").SetVisible(False)
    b.Add(f); f.SetPosition(mm(x, y)); f.SetOrientationDegrees(rot)
    if ref in BACK: f.Flip(mm(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.Reference().SetVisible(False)
    for p in f.Pads():
        n = nets.get((ref, p.GetNumber()))
        if n: p.SetNet(code[n]); pads.append((ref, n, p))
def rect(layer, x0, y0, x1, y1, w=0.05):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT); s.SetStart(mm(x0, y0)); s.SetEnd(mm(x1, y1)); s.SetLayer(layer); s.SetWidth(FromMM(w)); b.Add(s)
rect(pcbnew.Edge_Cuts, 0, 0, W, H)

# grid router: A* per connection, with rip-up of whatever nets are in the way
NX, NY = int(W/G)+1, int(H/G)+1
L = {0: F_Cu, 1: B_Cu}
hard = {(k, l): {} for k in "tv" for l in (0, 1)}
def mark(d, key, net): d.setdefault(key, set()).add(net)
for ref, n, p in pads:
    c = p.GetPosition(); bb = p.GetBoundingBox()
    for l in (0, 1):
        if not p.IsOnLayer(L[l]): continue
        sh = p.GetEffectiveShape(L[l])
        for i in range(max(0, int(ToMM(bb.GetLeft())/G)-8), min(NX, int(ToMM(bb.GetRight())/G)+9)):
            for j in range(max(0, int(ToMM(bb.GetTop())/G)-8), min(NY, int(ToMM(bb.GetBottom())/G)+9)):
                pt = mm(i*G, j*G)
                if sh.Collide(pt, FromMM(CLR+TW/2)): mark(hard["t", l], (i, j), n)
                if sh.Collide(pt, FromMM(CLR+VIA/2)): mark(hard["v", l], (i, j), n)
                if sh.Collide(pt, FromMM(VIA/2)): mark(hard["v", l], (i, j), "*")
# mounting hole
hx, hy, _ = PLACE["H1"]
for i in range(NX):
    for j in range(NY):
        d = math.hypot(i*G-hx, j*G-hy)
        for l in (0, 1):
            if d < 1.1+0.3+TW/2: mark(hard["t", l], (i, j), "*")
            if d < 1.1+0.3+VIA/2: mark(hard["v", l], (i, j), "*")
def disc(r):
    k = int(r/G)+1
    return [(i, j) for i in range(-k, k+1) for j in range(-k, k+1) if math.hypot(i, j)*G < r - 1e-9]
TT, TV, VV = disc(TW+CLR), disc(TW/2+VIA/2+CLR), disc(VIA+CLR)
soft = {(k, l): collections.defaultdict(collections.Counter) for k in "tv" for l in (0, 1)}
def stamp(net, path, d):
    vias = {a[1:] for a, c in zip(path, path[1:]) if a[0] != c[0]}
    for l, i, j in path:
        for ds_, k in ((TT, "t"), (TV, "v")):
            for a, c in ds_: soft[k, l][i+a, j+c][net] += d
    for i, j in vias:
        for l in (0, 1):
            for ds_, k in ((TV, "t"), (VV, "v")):
                for a, c in ds_: soft[k, l][i+a, j+c][net] += d
hist = collections.Counter()
def cost(k, l, i, j, net, pen):
    m = (EDGE + (TW if k == "t" else VIA)/2)/G
    if not (m <= i <= NX-1-m and m <= j <= NY-1-m): return None
    h = hard[k, l].get((i, j))
    if h and (h - {net}): return None
    s = soft[k, l].get((i, j)); q = 0
    if s: q = pen*sum(1 for n, v in s.items() if v > 0 and n != net)
    return q + (hist[l, i, j] if q else 0)
def search(net, src, dst, stub, pen):
    """dst: set of target cells; stub: any via down to the ground pour will do."""
    if dst:
        x0, x1 = min(c[1] for c in dst), max(c[1] for c in dst); y0, y1 = min(c[2] for c in dst), max(c[2] for c in dst)
    est = lambda i, j: 0 if stub else math.hypot(max(x0-i, 0, i-x1), max(y0-j, 0, j-y1))
    best = {s: 0 for s in src}; prev = {}; q = [(est(s[1], s[2]), s) for s in src]; heapq.heapify(q); done = set()
    while q:
        _, u = heapq.heappop(q)
        if u in done: continue
        done.add(u)
        if (u in dst) or (stub and u[0] == 1):
            path = [u]
            while path[-1] in prev: path.append(prev[path[-1]])
            return path[::-1]
        l, i, j = u; g = best[u]
        nb = [((l, i+a, j+c), math.hypot(a, c)*(1 if l == 0 else BCOST)) for a in (-1,0,1) for c in (-1,0,1) if a or c]
        for v, w in nb:
            if v in done: continue
            q_ = cost("t", v[0], v[1], v[2], net, pen)
            if q_ is None: continue
            d = g + w + q_
            if d < best.get(v, 1e9): best[v] = d; prev[v] = u; heapq.heappush(q, (d + est(v[1], v[2]), v))
        a, c = cost("v", 0, i, j, net, pen), cost("v", 1, i, j, net, pen); v = (1-l, i, j)
        if a is not None and c is not None and v not in done:
            d = g + 12 + a + c
            if d < best.get(v, 1e9): best[v] = d; prev[v] = u; heapq.heappush(q, (d + est(i, j), v))
    return None
def cells(p):
    c = p.GetPosition(); i, j = round(ToMM(c.x)/G), round(ToMM(c.y)/G)
    ls = [l for l in (0, 1) if p.IsOnLayer(L[l])]
    return [(l, i, j) for l in ls]
by = collections.defaultdict(list)
for ref, n, p in pads: by[n].append((ref, p))
jobs = [(n, None) for n in by if n != "GND"] + [("GND", k) for k, (r, p) in enumerate(by["GND"]) if r != "J1"]
def span(job):
    n, k = job
    if n == "GND": return -1
    xs = [p.GetPosition().x for _, p in by[n]]; return max(xs)-min(xs)
routes = {}; todo = collections.deque(sorted(jobs, key=span)); it = 0
def job_net(job): return job[0] if job[1] is None else f"GND"
owner = collections.defaultdict(set)
while todo and it < 600:
    job = todo.popleft(); it += 1; net = job[0]; pen = 15 + it*0.4
    if job[1] is not None:
        r = search(net, cells(by[net][job[1]][1]), set(), True, pen); paths = [r] if r else None
    else:
        ps = [cells(p) for _, p in by[net]]; tree = set(ps[0]); rest = ps[1:]; paths = []
        while rest:
            r = search(net, tree, {c for q in rest for c in q}, False, pen)
            if not r: paths = None; break
            paths.append(r); tree |= set(r)
            for q in [q for q in rest if set(q) & set(r)]: tree |= set(q); rest.remove(q)
    if paths is None: sys.exit(f"no path at all for {job}")
    hit = set()
    for path in paths:
        for a, c in zip([None]+path, path):
            chk = [("t", c[0])] + ([("v", 0), ("v", 1)] if a and a[0] != c[0] else [])
            for k, l in chk:
                for n, v in soft[k, l].get(c[1:], {}).items():
                    if v > 0 and n != net: hit.add(n); hist[l, c[1], c[2]] += 3
    for j2 in [j2 for j2 in routes if j2[0] in hit]:
        for path in routes.pop(j2): stamp(j2[0], path, -1)
        todo.append(j2)
    routes[job] = paths
    for path in paths: stamp(net, path, 1)
print("router iterations", it, "unrouted", list(todo))

def track(net, a, c, l):
    if a == c: return
    s = pcbnew.PCB_TRACK(b); s.SetStart(a); s.SetEnd(c); s.SetWidth(FromMM(TW)); s.SetLayer(L[l]); s.SetNet(code[net]); b.Add(s)
pt = lambda c: mm(round(c[1]*G, 3), round(c[2]*G, 3))
centre = {(n, c): p.GetPosition() for _, n, p in pads for c in cells(p)}
nv = 0
for (net, _), paths in routes.items():
    for path in paths:
        for e in (path[0], path[-1]):
            if (net, e) in centre: track(net, centre[net, e], pt(e), e[0])
        st = path[0]
        for k in range(1, len(path)):
            a, c = path[k-1], path[k]; nx = path[k+1] if k+1 < len(path) else None
            if a[0] != c[0]:
                v = pcbnew.PCB_VIA(b); v.SetPosition(pt(c)); v.SetWidth(FromMM(VIA)); v.SetDrill(FromMM(DRILL)); v.SetNet(code[net]); b.Add(v); nv += 1; st = c; continue
            if nx is None or tuple(q-p for p, q in zip(c, nx)) != tuple(q-p for p, q in zip(a, c)): track(net, pt(st), pt(c), c[0]); st = c
print("vias", nv)
for l in (F_Cu, B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(l); z.SetNet(code["GND"]); z.SetLocalClearance(FromMM(0.2)); z.SetMinThickness(FromMM(0.2))
    z.SetThermalReliefGap(FromMM(0.2)); z.SetThermalReliefSpokeWidth(FromMM(0.3)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in ((.4,.4),(W-.4,.4),(W-.4,H-.4),(.4,H-.4)): o.Append(FromMM(x), FromMM(y))
    b.Add(z)
def silk(s, x, y, size=0.9, layer=pcbnew.F_SilkS):
    q = pcbnew.PCB_TEXT(b); q.SetText(s); q.SetPosition(mm(x, y)); q.SetLayer(layer); q.SetTextSize(mm(size, size)); q.SetTextThickness(FromMM(0.15))
    if layer == pcbnew.B_SilkS: q.SetMirrored(True)
    b.Add(q)
for lay in (pcbnew.F_SilkS, pcbnew.B_SilkS): silk("+", 4.3, 2.6, 1.0, lay); silk("-", 4.3, 7.4, 1.0, lay)
silk("SOUND LED", 21, 2.2, 1.0, pcbnew.B_SilkS); silk("12V (6-14V)", 21, 4.2, 1.0, pcbnew.B_SilkS)
for x, n in ((13,"3V3"),(16,"GND"),(19,"UPDI"),(22,"CAL")): silk(n, x, 6.9, 0.8, pcbnew.B_SilkS)
# chain current passes straight between the paired pads
for y0, y1, n in ((1.4, 3.8, "+12V"), (6.2, 8.6, "GND")):
    for l in (F_Cu, B_Cu):
        q = pcbnew.PCB_TRACK(b); q.SetStart(mm(6, y0)); q.SetEnd(mm(6, y1)); q.SetWidth(FromMM(1.6)); q.SetLayer(l); q.SetNet(code[n]); b.Add(q)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# tie any top-side ground pocket that has no via down to the main bottom pour
fills = {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in b.Zones()}
through = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"] + [p.GetPosition() for r, n, p in pads if r == "J1" and n == "GND"]
main = max((fills[B_Cu].Outline(k) for k in range(fills[B_Cu].OutlineCount())), key=lambda o: abs(o.Area()))
through = [p for p in through if main.PointInside(p)]
for k in range(fills[F_Cu].OutlineCount()):
    o = fills[F_Cu].Outline(k)
    if any(o.PointInside(p, FromMM(VIA/2)) for p in through): continue
    spot = next((mm(i*G, j*G) for i in range(NX) for j in range(NY) if o.PointInside(mm(i*G, j*G)) and main.PointInside(mm(i*G, j*G))
                 and cost("v", 0, i, j, "GND", 1) == 0 and cost("v", 1, i, j, "GND", 1) == 0), None)
    if spot is None: print("ground pocket with no room for a via"); continue
    v = pcbnew.PCB_VIA(b); v.SetPosition(spot); v.SetWidth(FromMM(VIA)); v.SetDrill(FromMM(DRILL)); v.SetNet(code["GND"]); b.Add(v); print("stitched", ToMM(spot.x), ToMM(spot.y))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
