"""Draw sound-led.kicad_sch."""
from schlib import *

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
for y, n in ((60,"UPDI"),(62,"TX"),(64,"RX"),(66,"AUDIO"),(68,"VSENSE")): wire((96,y),(98,y)); label(n,98,y)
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
for i, n in enumerate(("+3V3","GND","UPDI")):
    x = 126 + 7*i
    place(f"TP{i+1}","Connector:TestPoint",x,126,value=n,fp="TestPoint:TestPoint_Pad_D1.5mm",txt=((1.5,-3),(1.5,-1.2)))
    wire((x,126),(x,130))
    if n == "+3V3": pwr(n,x,130,180)
    elif n == "GND": pwr(n,x,130)
    else: label(n,x,130)
# data chain; the resistors limit the current if 12 V touches a data wire
place("J2","Connector:TestPoint",78,98,value="DATA IN",fp="sound-led:WirePad_D1.8mm",txt=((1.5,-3),(1.5,-1.2)))
wire((78,98),(78,100)); wire((78,100),(81,100)); R("R11","4.7k",84,100,90); wire((87,100),(90,100)); label("RX",90,100)
wire((102,100),(105,100)); label("TX",102,100); R("R14","1k",108,100,90); wire((111,100),(114,100)); wire((114,98),(114,100))
place("J3","Connector:TestPoint",114,98,value="DATA OUT",fp="sound-led:WirePad_D1.8mm",txt=((1.5,-3),(1.5,-1.2)))
place("H1","Mechanical:MountingHole",130,142,value="Hang",fp="MountingHole:MountingHole_2.2mm_M2",txt=((3,-1),(3,1)))
for t, x, y in (("Microphone",12,28),("Preamp x51",42,44),("Controller",74,44),("LED driver, one LED per side",112,40),
                ("Power in and out, 6-14 V",10,112),("Regulator",60,112),("Decoupling",84,112),("Mid-rail reference",99,112),("Program",124,112),("Data in from the last board, out to the next",74,92)): text(t,x,y)
finish(os.path.join(HERE, "light", "sound-led.kicad_sch"), "Sound-reactive LED, net version")
