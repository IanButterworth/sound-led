# Net and wiring

A plain net carries the weight and a 3-core cable carries power and data. They stay separate so that a tug never lands on a
solder joint.

![One zone from above](img/zone.svg)

Each strand is a U: 13 boards out, 12 back. Bringing both ends to the hub does two jobs. The data comes back, so the laptop can
read levels and find faults, and power feeds in from both ends.

![Strand wiring](img/strand.svg)

![One hanging point](img/hanging.svg)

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
