# Cost and ordering

These figures are for the light board. The [hub board](hub.md) is costed on its own page.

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

Set up for JLCPCB, but not yet uploaded or quoted there. Upload `light/fab/sound-led-gerbers.zip`, `light/fab/bom.csv` and `light/fab/positions.csv`.

1. Choose **Standard** assembly on **both sides**. The Economic service only assembles one side.
2. Order as a **panel** of at least 70 x 70 mm with edge rails and fiducials. Two columns of ten boards with V-cuts is 80 x 100 mm
   plus rails. The files are for a single board, so ask the assembler to panelize, or panelize before uploading.
3. In the placement preview, check the rotation of every chip, diode and LED, and that D3 is on the bottom. KiCad and JLCPCB
   sometimes disagree on rotation, and a rotated part won't work.
4. Recheck stock. The microcontroller is the scarce one, with about 1,000 available. ATTINY402-SSNR (C616056) is a drop-in that
   costs about $0.20 more.
5. Boards arrive unprogrammed.
