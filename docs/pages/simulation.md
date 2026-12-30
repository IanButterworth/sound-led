---
hide:
  - toc
---

# Simulation

<iframe src="room.html" title="3D simulation of a clap crossing a town hall under a net of lights" style="width:100%;height:min(80vh,820px);border:0;border-radius:6px" allowfullscreen></iframe>

[Open it full screen](room.html){ .md-button }

**Click the floor or stage** to clap there, and **drag** to look around. The menus change the viewpoint and speed,
and fill the hall with people. **Real time** switches to true speed and back.

## What you are seeing

- **Lights:** 558 boards, 0.5 m apart, on a net strung between the balcony rails. Each lights up as sound reaches it.
- **Blue shell:** the sound itself, moving at 343 m/s and bouncing off the walls, stage and balconies.
- **Speed:** 60 times slower than real life unless you change it; the current speed is always shown at the top left. Sound really
  crosses this hall in about 65 ms, too fast for the eye to follow. Slow motion shows what the boards would [record](control.md).
- **Real time:** what you would see live, with the lights fading as slowly as the real boards do. There is one clap every 2 seconds.

## What is simplified

- The lights follow the direct sound and the first three bounces. Later echoes are left out.
- Sound does not bend around corners, so places hidden from the clap stay darker than they really would.
- How much each surface absorbs is an estimate.
- In slow motion the lights fade faster than the real ones, so each echo stands out.
