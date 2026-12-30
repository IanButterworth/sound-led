"""Draw hub/hub.kicad_sch: one 12 V input, four fused strands, and a Wi-Fi module that drives their data chains."""
import schlib
from schlib import *
project("hub")
schlib.OX, schlib.OY = 4, -3

TB3 = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal"
RT, DT = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "Diode_THT:D_DO-41_SOD81_P7.62mm_Horizontal"
def res(ref, v, x, y): place(ref, "Device:R", x, y, 90, value=v, fp=RT)
def term(ref, x, y, name, v, d):
    place(ref, "Connector_Generic:Conn_01x03", x, y, value=name, fp=TB3, txt=((0, -7), (0, -5)))
    wire((x-4, y-2), (x-6, y-2)); label(v, x-6, y-2, "right")
    wire((x-4, y), (x-5, y)); wire((x-5, y), (x-5, y+5)); pwr("GND", x-5, y+5)
    wire((x-4, y+2), (x-6, y+2)); label(d, x-6, y+2, "right")

for k in range(4):
    s, x, y = k + 1, 16 + 98*(k % 2), 26 + 37*(k // 2)
    text(f"Strand {s}", x-6, y-11)
    pwr("+12V", x-2, y-4); wire((x-2, y-4), (x-2, y)); wire((x-2, y), (x, y))
    place(f"F{s}", "Device:Polyfuse", x+3, y, 90, value="0.55A PTC", fp="Fuse:Fuse_BelFuse_0ZRE0055FF_L14.0mm_W4.1mm", txt=((0, -4), (0, 4)))
    chain((x+6, y), (x+8, y), (x+12, y)); label(f"V{s}", x+12, y)
    wire((x+8, y), (x+8, y+10)); wire((x+8, y+10), (x+6, y+10)); res(f"R{s+8}", "4.7k", x+3, y+10)
    wire((x, y+10), (x-2, y+10)); wire((x-2, y+10), (x-2, y+12)); place(f"D{s+2}", "Device:LED", x-2, y+15, 90, value="GREEN", fp="LED_THT:LED_D3.0mm", txt=((4, 0), (4, 2)))
    wire((x-2, y+18), (x-2, y+20)); pwr("GND", x-2, y+20)
    term(f"J{2*s}", x+34, y, f"{s} OUT", f"V{s}", f"DO{s}")
    term(f"J{2*s+1}", x+52, y, f"{s} BACK", f"V{s}", f"DI{s}")
    wire((x+24, y+14), (x+27, y+14)); label(f"TX{s}", x+24, y+14, "right"); res(f"R{s}", "1k", x+30, y+14); wire((x+33, y+14), (x+36, y+14)); label(f"DO{s}", x+36, y+14)
    wire((x+46, y+14), (x+49, y+14)); label(f"RX{s}", x+46, y+14, "right"); res(f"R{s+4}", "4.7k", x+52, y+14); wire((x+55, y+14), (x+58, y+14)); label(f"DI{s}", x+58, y+14)

text("12 V in", 10, 92)
place("J1", "Connector_Generic:Conn_01x02", 14, 102, 180, value="12V 2A fused", fp="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-2-5.0-H_1x02_P5.00mm_Horizontal", txt=((0, -5), (0, 5)))
wire((18, 100), (22, 100)); chain((22, 100), (26, 100), (30, 100)); wire((22, 100), (22, 97)); pwr("+12V", 22, 97); pwr("PWR_FLAG", 26, 100)
wire((18, 102), (22, 102)); wire((22, 102), (22, 106)); pwr("GND", 22, 106); wire((22, 106), (25, 106)); pwr("PWR_FLAG", 25, 106, 180)
place("D1", "Device:D_Schottky", 33, 100, 180, value="1N5819", fp=DT, txt=((0, -4), (0, 4)))
chain((36, 100), (40, 100), (44, 100), (50, 100)); pwr("PWR_FLAG", 44, 100)
place("C1", "Device:C_Polarized", 40, 105, value="47uF 25V", fp="Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"); wire((40, 100), (40, 102)); wire((40, 108), (40, 110)); pwr("GND", 40, 110)
text("5 V for the Wi-Fi module", 50, 90)
place("U1", "Converter_DCDC:R-78E5.0-0.5", 56, 100, fp="Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT", txt=((0, -6), (0, -4)))
wire((56, 106), (56, 110)); pwr("GND", 56, 110)
chain((62, 100), (68, 100), (72, 100)); place("C2", "Device:C_Polarized", 68, 105, value="47uF 25V", fp="Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"); wire((68, 100), (68, 102)); wire((68, 108), (68, 110)); pwr("GND", 68, 110)
# D2 stops USB power from feeding back into the converter
place("D2", "Device:D_Schottky", 75, 100, 180, value="1N5819", fp=DT, txt=((0, -4), (0, 4))); wire((78, 100), (81, 100)); label("5V", 81, 100)
text("Wi-Fi module, on 0.1 in pads; USB for programming", 100, 90)
place("U2", "sound-led:XIAO-ESP32-C3", 124, 106, fp="RF_Module:MCU_Seeed_ESP32C3", txt=((0, -11), (0, -9.4)))
for i, n in enumerate((None, "TX1", "TX2", "TX3", "TX4", "RX1", "RX2")):
    if n: wire((112, 100+2*i), (109, 100+2*i)); label(n, 109, 100+2*i, "right")
    else: nc(112, 100)
for i, n in enumerate(("5V", "GND", None, "RX4", None, None, "RX3")):
    if n == "GND": wire((136, 102), (142, 102)); wire((142, 102), (142, 104)); pwr("GND", 142, 104)
    elif n: wire((136, 100+2*i), (139, 100+2*i)); label(n, 139, 100+2*i)
    else: nc(136, 100+2*i)
for i in range(4): place(f"H{i+1}", "Mechanical:MountingHole", 20+14*i, 124, value="M3", fp="MountingHole:MountingHole_3.2mm_M3", txt=((3, -1), (3, 1)))
finish(os.path.join(HERE, "hub", "hub.kicad_sch"), "Sound LED hub, four strands")
