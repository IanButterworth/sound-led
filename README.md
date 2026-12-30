# Sound LED

**Documentation: <https://ianbutterworth.github.io/sound-led/>**

A 40 x 10 mm board that lights up with the loudness around it. The idea is to hang hundreds or thousands of them from a net and
watch how sound moves through a large room. Each board can be adjusted from a laptop over a single data wire.

[![Animation of a clap crossing a town hall and lighting up a net of boards](docs/pages/img/hall.webp)](https://ianbutterworth.github.io/sound-led/simulation/)

*Simulated, and slowed about 60 times. [Open the live version](https://ianbutterworth.github.io/sound-led/simulation/) to clap anywhere in the hall.*

![Front](light/fab/render-top.png)
![Back](light/fab/render-bottom.png)

**Status: not yet built.** It has only been checked in software.

- `light/`: the light board's KiCad project, fab files and firmware.
- `hub/`: the same for the hub board, which powers and controls 100 light boards.
- `control/`: the laptop software. `python3 control/soundnet.py serve --sim` runs it with simulated boards.
- `scripts/`: generate both boards. `scripts/build.sh` regenerates everything, runs all the checks and **overwrites edits made in KiCad**.
- `docs/`: the documentation. Preview it with `uvx --with-requirements docs/requirements.txt zensical serve -f docs/mkdocs.yml`.

Designed with Claude Code (Claude Opus 5.6).
