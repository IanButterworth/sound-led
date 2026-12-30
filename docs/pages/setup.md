# Setup and faults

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
- **Map:** the page assumes the layout [drawn here](net.md), with zones side by side. For any other layout, put positions in metres in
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
