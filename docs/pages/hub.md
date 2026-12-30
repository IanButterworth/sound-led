# Hub board

![Hub](img/hub.png)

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
