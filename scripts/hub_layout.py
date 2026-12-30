"""Layout of the hub board. Strands 1 and 2 leave by the top edge, 3 and 4 by the bottom; 12 V enters on the left, USB is on the right."""
BOARD = "hub/hub.kicad_pcb"
W, H, G = 92, 70, 0.25
BCOST = 4
BACK = set()
TW, CLR, VIA, DRILL, EDGE = 1.0, 0.3, 1.2, 0.6, 0.6
PLACE = {"J1": (6.2, 32.5, 270), "D1": (13.5, 35, 0), "C1": (24.5, 36, 0), "U1": (33, 37, 0), "C2": (44, 36, 0), "D2": (50.5, 35, 0), "U2": (79.5, 35, 270),
         "H1": (4, 4, 0), "H2": (88, 4, 0), "H3": (4, 66, 0), "H4": (88, 66, 0)}
TEXT = [("+", 6.2, 42.5, 1.5, "F"), ("-", 6.2, 27.6, 1.5, "F"), ("12V IN", 6.5, 25, 1.2, "F"), ("USB", 85, 22, 1.2, "F"),
        ("SOUND LED HUB", 78, 52, 1.5, "B"), ("12V IN, 2A FUSE", 78, 55, 1.2, "B"), ("LOOP EACH STRAND", 78, 58, 1.2, "B"), ("OUT TO BACK", 78, 61, 1.2, "B")]
for s in range(1, 5):
    top, c = s < 3, 28 + 24*((s-1) % 2)
    for ref, dx, name in ((f"J{2*s}", -6, "OUT"), (f"J{2*s+1}", 6, "BACK")):
        PLACE[ref] = (c+dx+3.5, 5.6, 180) if top else (c+dx-3.5, 64.4, 0)
        for i, w in enumerate("+-D"): TEXT.append((w, c+dx+(3.5-3.5*i)*(1 if top else -1), 10.2 if top else 59.8, 1.1, "F"))
        TEXT.append((f"{s} {name}", c+dx, 11.9 if top else 58.1, 1.1, "F"))
    y = lambda v: v if top else 70-v
    PLACE[f"F{s}"] = (c-2.55, y(14.5) - (0 if top else 1.9), 0)
    PLACE[f"R{s}"] = (c-10.5, y(20.5), 0); PLACE[f"R{s+4}"] = (c+1.5, y(20.5), 0)
    PLACE[f"R{s+8}"] = (c-10.5, y(25.5), 0); PLACE[f"D{s+2}"] = (c+3, y(25.5), 0)
HOLES = {f"H{i}": 1.6 for i in range(1, 5)}
LINKX, LINKW, LINKS = 0, 0, ()
