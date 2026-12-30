# Sound LED

A 40 x 10 mm board that lights up with the loudness around it. The idea is to hang hundreds or thousands of them from a net and
watch how sound moves through a large room.

![Front](fab/render-top.png)
![Back](fab/render-bottom.png)

It hangs by the hole at the power end, with the mic near the bottom and an LED on each side of the tip. Brightness covers 50 to
100 dB. Each board's sensitivity can be set from a laptop over a single data wire, and it works without one too.

**[NET.md](NET.md) covers the whole system:** the net and its wiring, the hub board that feeds 100 boards, control, and setup,
with diagrams.

**Status: not yet built.** It has only been checked in software: ERC, DRC, SPICE, and the firmware's level code run against a model
of the circuit, and the control software run with simulated boards. Build a few and work through [Bring-up](#bring-up) before ordering many.

Designed with Claude Code (Claude Opus 5.6).

## Power plan

**12 V DC bus, boards in parallel, split into zones of 100.** Never mains on the net.

| | Per board | Zone of 100 | 1,000 boards |
|---|---:|---:|---:|
| Idle (estimate, measure on prototypes) | 4 mA | 0.4 A | 4 A |
| LEDs at full | 6.5 mA | 0.65 A | 6.5 A |
| Design figure, with margin | 12 mA | 1.2 A | 12 A, 144 W |

- **Supplies:** three or four isolated 12 V supplies, each a current-limited Class 2 / LPS type of 60 W or less, with at most
  300 boards and their 3 hubs on each (80% load). Zones need no common ground because hubs are linked only by Wi-Fi.
- **Zone feeder:** 18 AWG pair, up to 20 m, 1.0 V drop. 2 A fuse at the supply.
- **Strand:** 25 boards at 0.5 m, four strands per zone. **Each strand needs its own 0.5 A fuse**, which the hub board has. With thin wire, a short at the
  far end draws under 2 A, so the zone fuse alone would let the wire overheat.
- **Voltage budget:** design for at least 9 V at the last board. Boards dim below about 7.0 V and go dark below about 6.0 V
  (measured after the input fuse and diode), then retry after 2 s.

Drop at the end of one strand fed from one end, all LEDs at full, 0.5 m spacing. Looping both ends back to the hub cuts it to about a
third or less:

| Wire | 25 boards | 50 boards | Current if shorted at the far end of 25 |
|---|---:|---:|---:|
| 22 AWG | 0.2 V | 0.8 V | 5.5 A |
| 24 AWG | 0.3 V | 1.3 V | 4.1 A |
| 28 AWG | 0.8 V | 3.2 V | 1.9 A |
| 30 AWG | 1.3 V | 5.1 V (too much) | 1.3 A |

On each board: a 50 mA resettable fuse, so one shorted board can't take down its strand; a diode against reversed wires; a
regulator for the audio section; and both LEDs in series, so one 6.5 mA current lights both.

### Reusing a Christmas light net

| Net type | Use it? |
|---|---|
| Plugs into the wall with no adapter | No. The wiring is at mains voltage. |
| Low-voltage adapter, ordinary LEDs | As a support net only. LEDs are normally in series groups, so each position has about 2-3 V across it, not the supply voltage. |
| 12 V addressable pixels (WS2811, three wires) | Yes. Every position has +12 V and ground in parallel. Its data wire can carry ours. |

Test before buying in bulk, on one net:

1. Unplugged, cut out two light positions far apart. The + wires at both must read near 0 ohm to each other, and so must the - wires.
   Anything else means series wiring.
2. Measure loop resistance: short + to - at the far end of a strand and measure at the near end. For 25 evenly spaced boards,
   drop is about 0.15 x that resistance, in volts. Keep it under 1.5 V, so under 10 ohm.
3. Check the net's rated load covers the boards, and don't let the wires carry load if the net has a separate support cord.

## Bring-up

1. One board on a bench supply: check idle and full current against the table.
2. 10 to 20 boards on one real strand: play loud noise, then stop. All LEDs must fade out. Measure voltage at the last board.
3. One zone of 100, including a deliberate short at the far end of a strand to prove the strand fuse trips.

## Key parts

These were picked for cost. The alternates have the same pinout and fit the same pads.

| Part | Fitted | Alternate |
|---|---|---|
| Mic, top port, -42 dBV/Pa | ZTS6117 (C481300) | GMA2718H09-F42-4P (C5142165); sensitivity varies more, so calibration matters more |
| 3.3 V regulator | UMW HT7533S (C347215) | TWGMC HT7533 (C5279052), or MCP1703A in SOT-23A |
| Op-amp | UMW MCP6001T-E/OT (C32713104) | Microchip MCP6001T-I/OT (C116490) |

Other HT7533 parts may use a different pin order. This board needs GND, VOUT, VIN on SOT-23 pads 1, 2, 3 (VIN is the lone lead).
Its datasheet gives no ripple rejection at audio frequencies, so check bring-up step 2 carefully.

## Cost

Estimates from published LCSC and JLCPCB prices on 2026-12-30, in US dollars. These are not quotes.

| | 25 boards | 100 boards | 1,000 boards |
|---|---:|---:|---:|
| Parts, with 3% spare | $42 | $131 | $1,114 |
| Assembly, both sides | $145 | $180 | $421 |
| Bare boards (a guess, not a listed price) | $10 | $20 | $60 |
| **Total** | **$197** | **$331** | **$1,595** |
| **Per board** | **$7.90** | **$3.30** | **$1.60** |
| Per board with 37.5% US import duty | $10.85 | $4.55 | $2.20 |

At 1,000 boards the parts come to $1.11 each: microcontroller $0.80, mic $0.10, op-amp $0.06, regulator $0.03, everything else $0.12.

- **Duty** is from one tariff lookup site and other sources disagree. Check with the assembler or a customs broker.
- **X-ray inspection** may be added because the mic's pads are hidden under it: about $20, $49 or $250 at these quantities.
- **Remote control** adds under a cent to each board (two resistors, not in the table). Hubs are about $18 per 100 boards in parts.
- **Not included:** shipping, tax, wire, fuses, hubs, 12 V supplies, net and rigging, a UPDI programmer, or the labor to program,
  calibrate and wire each board.

## Ordering

Set up for JLCPCB, but not yet uploaded or quoted there. Upload `fab/sound-led-gerbers.zip`, `fab/bom.csv` and `fab/positions.csv`.

1. Choose **Standard** assembly on **both sides**. The Economic service only assembles one side.
2. Order as a **panel** of at least 70 x 70 mm with edge rails and fiducials. Two columns of ten boards with V-cuts is 80 x 100 mm
   plus rails. The files are for a single board, so ask the assembler to panelize, or panelize before uploading.
3. In the placement preview, check the rotation of every chip, diode and LED, and that D3 is on the bottom. KiCad and JLCPCB
   sometimes disagree on rotation, and a rotated part won't work.
4. Recheck stock. The microcontroller is the scarce one, with about 1,000 available. ATTINY402-SSNR (C616056) is a drop-in that
   costs about $0.20 more.
5. Boards arrive unprogrammed.

## Firmware

`cd firmware && make` builds `sound-led.hex` (needs avr-gcc with ATtiny402 support). `make test` runs the level code on a computer.
Program through the UPDI, 3V3 and GND pads with any UPDI programmer.

Brightness covers 50 to 100 dB until changed. Calibration and all settings are done over the data wire: see [NET.md](NET.md). The
board measures a steady tone for about 2 s to calibrate, and rejects levels that are too far off.

## Files

- `sound-led.kicad_pro`: the KiCad 10 project, with its own symbols and footprints. [Schematic PDF](fab/schematic.pdf).
- `fab/`: Gerbers, parts list and placement file. The parts list and placement file use JLCPCB's column names, with an LCSC part
  number for every part.
- `firmware/`: source and a built `sound-led.hex`.
- `hub/`: the hub board, its fab files and its MicroPython firmware.
- `control/`: the laptop software. `python3 control/soundnet.py serve --sim` runs it with simulated boards.
- `scripts/`: both schematics and boards are generated by these. `./build.sh` regenerates everything and runs all the checks, and
  **overwrites edits made in KiCad**.
