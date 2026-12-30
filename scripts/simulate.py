"""Check the analog and LED circuits from the exported netlist with KiCad's bundled ngspice. usage: simulate.py netlist"""
import ctypes as ct, re, sys, os, tempfile
t = open(sys.argv[1]).read()
val = dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]+)"', t)); pin = {}
for i, n in enumerate(re.split(r"\(net\s", t[t.index("(nets"):])[1:]):
    name = re.search(r'\(name "([^"]*)"', n)[1]
    for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', n): pin[r, p] = {"GND": "0", "+12V": "vin", "+3V3": "v3"}.get(name, f"n{i}")
P = lambda r, *ps: " ".join(pin[r, str(p)] for p in ps)
c = ["r2", "vsup vin 0 12", f"RF1 {P('F1',1,2)} 10", f"D1 {P('D1',2,1)} sch", "V3 v3 0 3.3"]
for r, v in val.items():
    if re.match(r"[RC]\d", r): c.append(f"{r} {P(r,1,2)} {v.split()[0].replace('F','')}")
c += [f"Rleak{n} {n} 0 1G" for n in sorted(set(pin.values())) if n[0] == "n"]   # so undriven nets have a defined voltage
c += ["Vmic m 0 DC 1.1 AC 1", f"Rmic m {P('MK1',1)} 400", f"Imic {P('MK1',4,2)} 0.2m", f"XU {P('U1',3,4,1,5)} oa", f"Vpwm {P('U3',3)} 0 3.3", f"D2 {P('D2',2,1)} red", f"D3 {P('D3',2,1)} red", f"Q1 {P('Q1',3,1,2)} npn"]
c += """.model sch D(Is=1e-6 N=1.05 Rs=0.5)
.model red D(Is=3e-19 N=2 Rs=3)
.model npn NPN(Is=6.7f Bf=200 Vaf=74)
.subckt oa p n o v
G1 0 x p n 1
Rx x 0 100k
Cx x 0 0.159u
E1 o 0 x 0 1
.ends
.end""".split("\n")
ng = ct.CDLL("/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/libngspice.0.dylib"); log = []
cb = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)(lambda s, i, u: log.append(s.decode(errors="replace")) or 0)
ex = ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)(lambda *a: 0)
ng.ngSpice_Init(cb, None, ex, None, None, None, None)
ng.ngSpice_Circ((ct.c_char_p*(len(c)+1))(*[x.encode() for x in c], None))
def run(cmd, vec):
    f = tempfile.mktemp(); ng.ngSpice_Command(cmd.encode()); ng.ngSpice_Command(f"wrdata {f} {vec}".encode())
    f = f if os.path.exists(f) else f + ".data"
    if not os.path.exists(f): print("\n".join(log[-25:])); sys.exit("simulation failed")
    return [list(map(float, l.split())) for l in open(f) if l.strip()]
e = P("Q1", 2)
for v, x in run("dc vsup 4 14 1", f"v({e})"): print(f"input {v:4.0f} V   LED current {x/float(val['R10'])*1e3:4.1f} mA")
for f, x in run("ac dec 3 50 20k", f"vm({P('U1',1)})"): print(f"{f:7.0f} Hz  mic-to-ADC gain {x:5.1f}")
