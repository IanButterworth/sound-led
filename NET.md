# The net, the hubs and control

How to turn the light boards into a net whose boards can each be adjusted from a laptop, and which can record a sound crossing
the room.

**Status: a checked design, not yet built.** The control software, hub logic and the boards' data code have been run together on
simulated boards. No hub, strand or Wi-Fi link has been tried.

## The whole system

```mermaid
flowchart LR
  L["Laptop<br/>control page"] -- "Ethernet or Wi-Fi" --> W["Own Wi-Fi router"]
  W -. Wi-Fi .-> H1["Hub, zone 1"]
  W -. Wi-Fi .-> H2["Hub, zone 2"]
  W -. Wi-Fi .-> H3["Hub, zone 3 ..."]
  P["12 V supply, 60 W<br/>up to 3 zones"] -- "2 A fuse" --> H1
  P -- "2 A fuse" --> H2
  P -- "2 A fuse" --> H3
  H1 <== "12 V + data" ==> S1["Strand 1<br/>25 boards"]
  H1 <== "12 V + data" ==> S2["Strand 2<br/>25 boards"]
  H1 <== "12 V + data" ==> S3["Strand 3<br/>25 boards"]
  H1 <== "12 V + data" ==> S4["Strand 4<br/>25 boards"]
```

| | Per zone | 1,000 boards |
|---|---:|---:|
| Light boards | 100 | 1,000 |
| Hubs | 1 | 10 |
| Strands | 4 | 40 |
| Power at 12 V, all lit, hub included | 1.3 A | 13 A |
| Net area at 0.5 m spacing | about 4 x 6 m | about 250 m² |

Every board works by itself. The data link only changes settings and reads levels, so if the laptop, Wi-Fi or a hub's radio
fails, the net keeps lighting up with its last settings.

## The net

A plain net carries the weight and a 3-core cable carries power and data. They stay separate so that a tug never lands on a
solder joint.

![One zone from above](docs/zone.svg)

Each strand is a U: 13 boards out, 12 back. Bringing both ends to the hub does two jobs. The data comes back, so the laptop can
read levels and find faults, and power feeds in from both ends.

![Strand wiring](docs/strand.svg)

![One hanging point](docs/hanging.svg)

**Cable:** 3-core, 24 AWG or thicker. Worst drop on a full strand with 2 m leads, all LEDs lit:

| Wire | Loop, as designed | One side cut |
|---|---:|---:|
| 22 AWG | 0.1 V | 0.3 V |
| 24 AWG | 0.1 V | 0.4 V |
| 28 AWG | 0.3 V | 1.0 V |

Don't use 28 AWG: with one side cut, a short at the far end draws about 1.7 A, too close to the 1.25 A trip point of the strand's fuse.

**Building strands:** make them on a bench, not on the net. Each board has six joints, so 1,000 boards is 6,000 joints, roughly
50 hours at 30 seconds each. Put a 3-way plug on both ends, so a bad strand can be swapped in a minute, and make one spare per zone.
For more than a few hundred boards, ask the assembler to quote for soldered or crimped cables.

**Reusing a light net:** a 12 V WS2811 pixel string already has the right three wires. Cut out each pixel and solder a board in its
place, following the pixel's data direction. Usual spacing is 7 to 15 cm, so 50 cm spacing needs a custom order. Ordinary
two-wire light nets can carry power but not data. The boards still work on them without remote control.

## The hub board

![Hub](hub/fab/render-top.png)

One per 100 boards, 92 x 70 mm, all through-hole apart from the Wi-Fi module's edge pads, so it can be soldered by hand.

```mermaid
flowchart LR
  IN["12 V in"] --> F["4 resettable fuses, 0.55 A<br/>a light on each"]
  F --> OUT["OUT and BACK terminals<br/>+ of each strand"]
  IN --> C["5 V converter"] --> M["Wi-Fi module<br/>XIAO ESP32-C3"]
  M -- "data out" --> DO["4 OUT terminals"]
  DI["4 BACK terminals"] -- "data in" --> M
```

- A shorted strand trips its own fuse and its light goes out. The other three carry on.
- Parts are about **$18 per hub**, or 18 cents per light board: module $5, converter $3, fuses $1.50, and guesses of $5 for
  terminals, $1.50 for small parts and $2 for the bare board. Not included: shipping, duty, a box.
- Fit the antenna that comes with the module, and keep it outside any metal box.
- **Never connect 12 V to a D terminal.** It can destroy boards. Check each strand with a meter before its first power-up: no
  short between any two of the three wires.

Files are in `hub/`: the KiCad project, `fab/` for ordering, and `firmware/`.

## How data moves

One frame passes down the strand, and each board handles it and passes it on one byte later. A board knows its address by counting
the boards the frame has passed through, so all boards are identical and a swapped board needs no setup beyond calibration.

```mermaid
sequenceDiagram
  participant L as Laptop
  participant H as Hub
  participant A as Board 1
  participant B as Board 2
  participant Z as Board 25
  L->>H: levels, please (Wi-Fi)
  H->>A: frame with 25 empty slots
  A->>B: slot 1 filled
  B->>Z: slots 1 and 2 filled
  Z->>H: all 25 filled
  H->>L: 100 levels, from 4 strands
```

The data wire is a 57,600 baud, 3.3 V serial link. Every frame has a checksum, and boards ignore damaged ones. By calculation a
whole zone can be read about 10 times a second.

## Control

`python3 control/soundnet.py serve` finds the hubs and opens a page on the laptop. Try it now with no hardware by adding `--sim`.

- **Map:** every board, colored by the loudness it hears. Click one or drag around several.
- **Per board or group:** sensitivity, the level where it starts to glow, range, fade speed, brightness limit.
- **Flash:** makes boards blink so you can find them on the net.
- **Record a clap:** all boards record 105 ms of loudness in 1.6 ms steps, starting together, and the page plays it back slowly.
  Sound moves 0.56 m per step, about one board spacing. This is the clearest view of sound crossing the room, because the eye can't
  follow it live.
- **Save:** stores settings on the boards, so they survive a power cut.

The same functions work from the command line (`status`, `set`, `cal`, `record out.csv`); see `soundnet.py --help`.

**Timing between hubs:** the laptop measures each hub's clock and gives all hubs one start time. In simulation, with up to 6 ms of
random network delay, three hubs started within 1 ms (0.3 m of sound travel). Real Wi-Fi needs measuring.

**Security:** messages to hubs have no password, so anyone on that Wi-Fi could change settings. Give the net its own router with
a WPA2 password and nothing else on it.

## Setting it up

```mermaid
flowchart TD
  A["Program each light board<br/>through its UPDI pads"] --> B["Build a strand on the bench"]
  B --> C{"Meter: no shorts<br/>between the 3 wires?"}
  C -- no --> B
  C -- yes --> D["Plug into a bench hub, run status"]
  D --> E{"25 boards answer?"}
  E -- no --> F["Fix the place status names"] --> C
  E -- yes --> G["Calibrate the strand<br/>with a steady 80 dB tone, save"]
  G --> H["Hang it, plug into the zone's hub"]
  H --> I["Flash boards to check the map"]
  I --> J["Adjust in the room, save"]
```

- **Hub:** install MicroPython for the ESP32-C3 on the module. Copy `config.example.json` to `config.json` and set a different `name`
  for each hub, plus the Wi-Fi name and password. Then copy `hub.py`, `main.py` and `config.json` onto it.
- **Calibrating:** every board in the strand must hear the same level. Lay the strand out at equal distance from the speaker and
  check the level with a sound meter. The page always uses 80 dB; `soundnet.py cal` accepts other levels.
- **Map:** the page assumes the layout drawn above, with zones side by side. For any other layout, put positions in metres in
  `control/net.json`, for example `{"positions": {"zone-1/1/1": [0, 0]}}`.
- **Swapped a board or strand?** `soundnet.py push` sends the stored settings again, then `save`. Calibrate a new board first.

## When something breaks

| What fails | What you see | What still works |
|---|---|---|
| Laptop, router or hub radio | page stops updating | all lights, with their last settings |
| One data joint | `status` names the board where data stops | all lights; settings reach boards before the break |
| One + or − joint | nothing, or slightly lower voltage | everything, fed from the other end |
| Short on a strand | that strand and its hub light go dark | the other three strands |
| Dead chip on a board | same as a data joint | every other light |

## Build in this order

1. **Two light boards and a USB serial adapter or one hub on the bench.** Proves the data link, and shows whether data on the wire
   leaks into the mic signal. That is the main electrical risk, because the data pin sits next to the mic input.
2. **One full strand of 25.** Cut the data wire on purpose and check that `status` names the right place. Short the far end and check
   that the fuse trips.
3. **One zone of 100, hung up.** Record a clap and compare it with the distance to each board.
4. **Two zones.** Record a clap midway between them to measure the timing difference between hubs.
5. Then order the rest.
