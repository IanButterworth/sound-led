# Sound LED

<iframe src="room.html" title="3D simulation of a clap crossing a town hall under a net of lights" style="width:100%;height:min(75vh,560px);border:0;border-radius:6px" allowfullscreen></iframe>

*A clap crossing a town hall under a net of 558 lights, simulated and slowed 60 times. Click the floor to clap there, or press Real time to see it at
true speed.*

[Open the simulation](simulation.md){ .md-button .md-button--primary }

A 40 x 10 mm board that lights up with the loudness around it. Hang hundreds or thousands of them from a net and watch how sound
moves through a large room. Each board's sensitivity can be set from a laptop over a single data wire, and it works without one too.

![Front of the light board](img/light-front.png)
![Back of the light board](img/light-back.png)

!!! warning "Not yet built"
    Everything here has only been checked in software: electrical and layout rules, a circuit simulation, the firmware's level code
    against a model of the circuit, and the control software with simulated boards. No board, hub, strand or Wi-Fi link has been
    tried. [Build a few first](setup.md#build-in-this-order).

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

## Where to go next

- [Simulation](simulation.md): clap anywhere in a town hall and watch the net respond.
- [Light board](light-board.md): the parts, first tests and firmware.
- [Net and wiring](net.md): how strands are laid out, wired and hung.
- [Power](power.md): supplies, fuses, wire sizes and reusing a light net.
- [Hub board](hub.md): feeds and controls 100 boards.
- [Control](control.md): the laptop page, recording a clap, and how data moves.
- [Setup and faults](setup.md): commissioning, build order and what to do when something breaks.
- [Cost and ordering](ordering.md): estimates and how to order the boards.

Designed with Claude Code (Claude Opus 5.6).
