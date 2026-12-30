"""Generate sound-led.kicad_sch. Coordinates are in units of 1.27 mm."""
import os, re, uuid, math
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sound-led.kicad_sch")
HERE = os.path.dirname(OUT)
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
U, OX, OY = 1.27, 30, -14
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
        p = f"{HERE if lib == 'sound-led' else LIB}/{lib}.kicad_sym"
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
    body.append(f'''(symbol (lib_id "{lid}") (at {X} {Y} {rot}) (unit {unit}) (exclude_from_sim no) (in_bom {"no" if ref[:2] in ("TP", "H1", "J1") else "yes"}) (on_board yes) (dnp no) (uuid "{uid()}")
{prop("Reference", ref, t1, power, just)} {prop("Value", value, t2, False, "" if power else just)} {prop("Footprint", fp, (0,0), True)} {prop("Datasheet", "", (0,0), True)}
{" ".join(prop(k, v, (0,0), True) for k, v in fields)}
{" ".join(f'(pin "{n}" (uuid "{uid()}"))' for n in nums)}
(instances (project "sound-led" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))''')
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

# microphone
pwr("+3V3", 24, 36); wire((24,36),(24,38)); R("R1","1k",24,41); chain((24,44),(24,46),(24,48))
C("C3","10uF",14,51,fp=C6); wire((14,48),(14,46),(24,46)); wire((14,54),(14,56)); pwr("GND",14,56); label("VMIC",16,46)
place("MK1","sound-led:ZTS6117",24,54,fp="sound-led:MEMS_Mic_TopPort_2.75x1.85mm",txt=((5,-5),(5,-3)))
wire((23,60),(23,62)); wire((25,60),(25,62)); wire((23,62),(25,62)); pwr("GND",23,62)
wire((30,54),(30,58)); wire((30,58),(31,58)); label("MIC",30,55)
C("C4","100nF",34,58,90)
# preamp, gain 51, 16 kHz low-pass
chain((37,58),(38,58),(46,58)); R("R3","100k",38,63); wire((38,58),(38,60)); wire((38,66),(38,69)); label("VREF",38,69,"right")
place("U1","Amplifier_Operational:MCP6001-OT",52,60,value="MCP6001T-E/OT(UMW)",fp="Package_TO_SOT_SMD:SOT-23-5",txt=((4,-6),(4,-4)))
wire((50,54),(50,52)); pwr("+3V3",50,52); wire((50,66),(50,68)); pwr("GND",50,68)
wire((46,62),(44,62),(44,76)); wire((44,76),(49,76)); R("R6","100k",52,76,90); wire((55,76),(60,76)); wire((60,76),(60,60)); wire((58,60),(60,60))
wire((44,76),(44,84)); wire((44,84),(49,84)); C("C9","100pF",52,84,90); wire((55,84),(60,84),(60,76))
wire((44,84),(44,86)); R("R7","2k",44,89); wire((44,92),(44,94)); C("C6","1uF",44,97); wire((44,100),(44,102)); pwr("GND",44,102)
wire((60,60),(62,60)); label("AUDIO",62,60)
# controller
place("U3","MCU_Microchip_ATtiny:ATtiny402-SS",84,66,fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",txt=((2,-15),(2,-13)))
wire((84,54),(84,52)); pwr("+3V3",84,52); wire((84,78),(84,80)); pwr("GND",84,80)
for y, n in ((60,"UPDI"),(64,"CAL"),(66,"AUDIO"),(68,"VSENSE")): wire((96,y),(98,y)); label(n,98,y)
nc(96,62)
# LED driver, 6.5 mA current sink
wire((96,70),(110,70)); label("PWM",97,70); R("R8","4.7k",113,70,90); chain((116,70),(118,70),(122,70)); wire((118,70),(118,72)); R("R9","3.3k",118,75); wire((118,78),(118,80)); pwr("GND",118,80)
place("Q1","Transistor_BJT:MMBT3904",126,70,fp="Package_TO_SOT_SMD:SOT-23",txt=((4,-1),(4,1)))
wire((128,74),(128,76)); R("R10","100",128,79); wire((128,82),(128,84)); pwr("GND",128,84)
for d, y in (("D2",53),("D3",61)): place(d,"Device:LED",128,y,90,value="RED",fp="LED_SMD:LED_0805_2012Metric",txt=((-3,-1),(-3,1)))
wire((128,56),(128,58)); wire((128,64),(128,66)); wire((128,50),(128,46)); label("VP",128,46)
# power input: resettable fuse, reverse-polarity diode
place("J1","Connector_Generic:Conn_01x04",14,128,180,value="12V in/out",fp="sound-led:WirePads_1x04_P2.4mm",txt=((0,-7),(0,5)))
wire((18,124),(22,124)); wire((18,126),(22,126)); wire((22,126),(22,124)); wire((22,124),(22,121)); pwr("+12V",22,121)
wire((18,128),(22,128)); wire((22,128),(22,130)); wire((18,130),(22,130)); wire((22,130),(22,133)); pwr("GND",22,133)
chain((22,124),(26,124),(28,124)); pwr("PWR_FLAG",26,124); wire((22,130),(27,130)); pwr("PWR_FLAG",27,130,180)
place("F1","Device:Polyfuse",31,124,90,value="50mA PTC",fp="Fuse:Fuse_0603_1608Metric",txt=((-2,3),(-2,5)))
place("D1","Device:D_Schottky",37,124,180,value="B5819WS",fp="Diode_SMD:D_SOD-323",txt=((1,3),(1,5)))
chain((40,124),(44,124),(48,124),(54,124),(60,124)); label("VP",41,124); pwr("PWR_FLAG",44,124)
C("C1","10uF 25V",48,129,fp=C8,txt=((-9,1),(-9,3))); wire((48,124),(48,126)); wire((48,132),(48,134)); pwr("GND",48,134)
R("R12","100k",54,129); wire((54,124),(54,126)); chain((54,132),(54,134),(54,136)); R("R13","22k",54,139); wire((54,142),(54,144)); pwr("GND",54,144)
wire((54,134),(56,134)); label("VSENSE",56,134)
place("U2","sound-led:HT7533S",66,124,fp="Package_TO_SOT_SMD:SOT-23",txt=((0,-7),(0,-5)))
chain((72,124),(76,124)); wire((76,124),(76,121)); pwr("+3V3",76,121); wire((76,124),(76,126)); C("C2","10uF",76,129,fp=C6); wire((76,132),(76,134)); pwr("GND",76,134)
wire((66,130),(66,132)); pwr("GND",66,132)
for ref, x in (("C7",86),("C8",93)): C(ref,"100nF",x,129); wire((x,126),(x,124)); pwr("+3V3",x,124); wire((x,132),(x,134)); pwr("GND",x,134)
# mid-rail reference
pwr("+3V3",103,118); wire((103,118),(103,120)); R("R4","100k",103,123); chain((103,126),(103,128),(103,130)); R("R5","100k",103,133); wire((103,136),(103,138)); pwr("GND",103,138)
chain((103,128),(111,128),(118,128)); label("VREF",118,128,"right"); wire((111,128),(111,130)); C("C5","1uF",111,133); wire((111,136),(111,138)); pwr("GND",111,138)
# programming and calibration pads
for i, n in enumerate(("+3V3","GND","UPDI","CAL")):
    x = 126 + 7*i
    place(f"TP{i+1}","Connector:TestPoint",x,126,value=n,fp="TestPoint:TestPoint_Pad_D1.5mm",txt=((1.5,-3),(1.5,-1.2)))
    wire((x,126),(x,130))
    if n == "+3V3": pwr(n,x,130,180)
    elif n == "GND": pwr(n,x,130)
    else: label(n,x,130)
place("H1","Mechanical:MountingHole",130,142,value="Hang",fp="MountingHole:MountingHole_2.2mm_M2",txt=((3,-1),(3,1)))
for t, x, y in (("Microphone",12,28),("Preamp x51",42,44),("Controller",74,44),("LED driver, one LED per side",112,40),
                ("Power in and out, 6-14 V",10,112),("Regulator",60,112),("Decoupling",84,112),("Mid-rail reference",99,112),("Program / calibrate",124,112)): text(t,x,y)

def on(p, s):
    (a, b), (c, d) = s
    return min(a,c) <= p[0] <= max(a,c) and min(b,d) <= p[1] <= max(b,d)
for p in sorted(set(ends)):
    if ends.count(p) + sum(on(p, s) and p not in s for s in segs)*2 >= 3:
        X, Y = mm(*p); body.append(f'(junction (at {X} {Y}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')
open(OUT, "w").write(f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A4")
(title_block (title "Sound-reactive LED, net version") (rev "1"))
(lib_symbols {"".join(map(dump, cache.values()))})
{chr(10).join(body)}
(sheet_instances (path "/" (page "1"))) (embedded_fonts no))''')
print("wrote", OUT)
