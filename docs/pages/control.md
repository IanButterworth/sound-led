# Control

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
