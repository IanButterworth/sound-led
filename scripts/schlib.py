"""Shared schematic drawing helpers. Coordinates are in units of 1.27 mm."""
import os, re, uuid, math
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
U, OX, OY = 1.27, 30, -14
PROJECT = "sound-led"
NS = uuid.UUID("5d0f1a52-7c0e-4a7e-9d5c-0123456789ab"); _n = [0]
def uid():
    _n[0] += 1
    return str(uuid.uuid5(NS, str(_n[0])))
ROOT = str(uuid.uuid5(NS, "root"))

class Q(str): pass
def parse(s):
    st = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', s):
        if m[2] == "(": st.append([])
        elif m[2] == ")": x = st.pop(); st[-1].append(x)
        elif m[3] is not None: st[-1].append(m[3])
        else: st[-1].append(Q(m[1]))
    return st[0][0]
def dump(x):
    if isinstance(x, list): return "(" + " ".join(map(dump, x)) + ")\n"
    return f'"{x}"' if isinstance(x, Q) else x
def kids(x, k): return [c for c in x if isinstance(c, list) and c[0] == k]

libs, cache = {}, {}
def symbol(lid):
    if lid in cache: return cache[lid]
    lib, name = lid.split(":")
    if lib not in libs:
        p = f"{HERE + '/light' if lib == 'sound-led' else LIB}/{lib}.kicad_sym"
        if os.path.isdir(f"{LIB}/{lib}.kicad_symdir"): p = f"{LIB}/{lib}.kicad_symdir/{name}.kicad_sym"
        libs[lib] = {s[1]: s for s in kids(parse(open(p).read()), "symbol")}
    s = libs[lib][name]
    ext = kids(s, "extends")
    if ext:
        parent = libs[lib][ext[0][1]]
        props = {p[1]: p for p in kids(s, "property")}
        flat = ["symbol", Q(name)]
        for c in parent[2:]:
            if c[0] == "property": c = props.pop(c[1], c)
            elif c[0] == "symbol": c = ["symbol", Q(c[1].replace(parent[1], name, 1))] + c[2:]
            flat.append(c)
        i = max(i for i, c in enumerate(flat) if c[0] == "property") + 1
        flat[i:i] = list(props.values())
        s = flat
    s = ["symbol", Q(lid)] + s[2:]
    cache[lid] = s
    return s

body, pins, segs, ends = [], {}, [], []
def f(v): return f"{v:.4f}".rstrip("0").rstrip(".")
def mm(x, y): return f((x + OX) * U), f((y + OY) * U)
LCSC = {"10uF 25V": "C15850", "10uF": "C19702", "100nF": "C1525", "1uF": "C52923", "100pF": "C1546", "B5819WS": "C7420331", "RED": "C84256",
        "50mA PTC": "C7472511", "MMBT3904": "C20526", "100k": "C25741", "2k": "C4109", "1k": "C11702", "4.7k": "C25900", "3.3k": "C25890",
        "100": "C25076", "22k": "C25768", "ATtiny402-SS": "C2053235", "ZTS6117": "C481300", "HT7533S": "C347215", "MCP6001T-E/OT(UMW)": "C32713104"}
def place(ref, lid, x, y, rot=0, unit=1, value=None, fp="", txt=None):
    s = symbol(lid); name = lid.split(":")[1]
    value = value or name; nums = []
    fields = [("LCSC", LCSC[value])] if value in LCSC else []
    for sub in kids(s, "symbol"):
        if int(sub[1].rsplit("_", 2)[1]) not in (0, unit): continue
        for p in kids(sub, "pin"):
            px, py = map(float, kids(p, "at")[0][1:3]); a = math.radians(rot)
            rx, ry = px*math.cos(a) - py*math.sin(a), px*math.sin(a) + py*math.cos(a)
            num = kids(p, "number")[0][1]; nums.append(num)
            pins[ref, num] = (round(x + rx/U, 3), round(y - ry/U, 3)); ends.append(pins[ref, num])
    power = ref.startswith("#")
    horiz = rot in (90, 270) and lid.startswith("Device:C") or rot == 90 and lid == "Device:R"
    t1, t2 = txt or (((0, -3.4), (0, 3.4)) if horiz else ((2.2, -1), (2.2, 1)))
    just = "" if horiz or (txt and t1[0] == 0) else "(justify left)"
    if power: t1 = (0, 0); t2 = (0, -3) if "+" in lid or rot == 0 and "FLAG" in lid else (0, 3.6)
    def prop(k, v, d, hide=False, j=""):
        X, Y = mm(x + d[0], y + d[1])
        ang = 90 if rot in (90, 270) else 0
        return f'(property "{k}" "{v}" (at {X} {Y} {ang}) {"(hide yes)" if hide else ""} (effects (font (size 1.27 1.27)) {j}))'
    X, Y = mm(x, y)
    body.append(f'''(symbol (lib_id "{lid}") (at {X} {Y} {rot}) (unit {unit}) (exclude_from_sim no) (in_bom {"no" if ref[:2] == "TP" or ref[0] == "H" or "Wire" in fp else "yes"}) (on_board yes) (dnp no) (uuid "{uid()}")
{prop("Reference", ref, t1, power, just)} {prop("Value", value, t2, False, "" if power else just)} {prop("Footprint", fp, (0,0), True)} {prop("Datasheet", "", (0,0), True)}
{" ".join(prop(k, v, (0,0), True) for k, v in fields)}
{" ".join(f'(pin "{n}" (uuid "{uid()}"))' for n in nums)}
(instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))''')
def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], (a, b)
        segs.append((a, b)); ends.extend((a, b))
        body.append(f'(wire (pts (xy {" ".join(mm(*a))}) (xy {" ".join(mm(*b))})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
def label(n, x, y, just="left"):
    X, Y = mm(x, y)
    body.append(f'(label "{n}" (at {X} {Y} 0) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{uid()}"))')
_p = [0]
def pwr(kind, x, y, rot=0):
    _p[0] += 1
    place(f"#{'FLG' if kind == 'PWR_FLAG' else 'PWR'}{_p[0]:02d}", f"power:{kind}", x, y, rot)
def text(t, x, y, size=1.8):
    X, Y = mm(x, y)
    body.append(f'(text "{t}" (exclude_from_sim no) (at {X} {Y} 0) (effects (font (size {size} {size})) (justify left)) (uuid "{uid()}"))')

R4, C4 = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric"
C6, C8 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"
def R(ref, v, x, y, rot=0): place(ref, "Device:R", x, y, rot, value=v, fp=R4)
def C(ref, v, x, y, rot=0, fp=C4, txt=None): place(ref, "Device:C", x, y, rot, value=v, fp=fp, txt=txt)
def nc(x, y):
    X, Y = mm(x, y); body.append(f'(no_connect (at {X} {Y}) (uuid "{uid()}"))')
def chain(*pts):
    for a, b in zip(pts, pts[1:]): wire(a, b)

def project(name):
    global PROJECT
    PROJECT = name
def on(p, s):
    (a, b), (c, d) = s
    return min(a,c) <= p[0] <= max(a,c) and min(b,d) <= p[1] <= max(b,d)
def finish(path, title):
    for p in sorted(set(ends)):
        if ends.count(p) + sum(on(p, s) and p not in s for s in segs)*2 >= 3:
            X, Y = mm(*p); body.append(f'(junction (at {X} {Y}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')
    open(path, "w").write(f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A4")
(title_block (title "{title}") (rev "1"))
(lib_symbols {"".join(map(dump, cache.values()))})
{chr(10).join(body)}
(sheet_instances (path "/" (page "1"))) (embedded_fonts no))''')
    print("wrote", path)
