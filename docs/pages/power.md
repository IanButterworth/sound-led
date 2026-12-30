# Power

**12 V DC bus, boards in parallel, split into zones of 100.** Never mains on the net.

| | Per board | Zone of 100 | 1,000 boards |
|---|---:|---:|---:|
| Idle (estimate, measure on prototypes) | 4 mA | 0.4 A | 4 A |
| LEDs at full | 6.5 mA | 0.65 A | 6.5 A |
| Design figure, with margin | 12 mA | 1.2 A | 12 A, 144 W |

- **Supplies:** four isolated 12 V supplies for 1,000 boards, each a current-limited Class 2 / LPS type of 60 W or less, with at most
  300 boards and their 3 hubs on each (80% load). Zones need no common ground because hubs are linked only by Wi-Fi.
- **Zone feeder:** 18 AWG pair, up to 20 m, 1.0 V drop. 2 A fuse at the supply.
- **Strand:** 25 boards at 0.5 m, four strands per zone. **Each strand needs its own 0.5 A fuse**, which the [hub board](hub.md) has. With thin
  wire, a short at the far end draws under 2 A, so the zone fuse alone would let the wire overheat.
- **Voltage budget:** design for at least 9 V at the last board. Boards dim below about 7.0 V and go dark below about 6.0 V
  (measured after the input fuse and diode), then retry after 2 s.

Drop at the end of one strand fed from one end, all LEDs at full, 0.5 m spacing, no lead-in cable. Looping both ends
back to the hub cuts it to about a third or less; see [the net](net.md) for that layout with 2 m leads.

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
