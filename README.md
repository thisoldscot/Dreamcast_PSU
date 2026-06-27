# Dreamcast USB-C PD Power Supply

[![CC BY-NC-SA 4.0][cc-by-nc-sa-shield]][cc-by-nc-sa]

## About the Project

| ![Dreamcast USB-C PD Power Supply](https://github.com/thisoldscot/Dreamcast_PSU/blob/main/images/DreamcastPSU.png) |
| :----------------------------------------------------------------------------------------: |

A plug-and-play internal power supply that replaces the Sega Dreamcast's original
mains PSU with a single **USB-C Power Delivery** input. It negotiates a high-voltage
profile from any compliant USB-C charger or power bank and generates the console's
**+3.3 V**, **+5 V**, and **+12 V** rails — efficiently, with low ripple, and with no
soldering to the mainboard.

Designed in **KiCad 10** to drop into the original PSU bay and mate with the stock
mainboard power connector. The focus is **efficiency** (synchronous regulation, no fan)
and **low electrical noise / EMI** (multi-stage filtering, careful grounding, optional
low-noise rail for the CPU/GPU) so a 25-year-old console runs clean and cool.

> ⚠️ **Work in progress.** This repository currently holds the design brief, staged
> roadmap, and a blank KiCad 10 project. See [`DESIGN.md`](DESIGN.md) for the full
> specification, the open **[CONFIRM]** items, and the stage-by-stage plan.

---

## Features

- **Universal USB-C PD input** — any ≥30 W charger that offers 15 V or 20 V, on a
  standard cable (negotiated by a CYPD3177 sink; rails enable only on a valid contract).
- **Three regulated rails** — +3.3 V @ 5 A, +5 V @ 5 A, +12 V @ 2 A.
- **Efficient** — synchronous buck conversion (spread-spectrum), no active cooling.
- **Low noise / EMI** — input filter, two-stage per-rail filtering, solid ground strategy.
- **GDEMU-safe 12 V** — preload + OVP clamp so the unloaded 12 V rail can't spike.
- **Protected** — input OVP clamp, per-rail current limit, output OVP, thermal shutdown,
  clean soft-start sequencing.
- **Drop-in** — replicates the stock PSU outline, reusing the original mounting holes and
  on/off switch connector; mates the stock power connector. No cutting, no soldering.
- **Mod-friendly** — status LEDs (VIN/ON/per-rail OK) and auxiliary 12 V / 5 V / 3V3
  output headers.

---

## Repository Contents

| Path | Contents |
|------|----------|
| `DreamcastPSU.kicad_pro/.kicad_sch/.kicad_pcb` | KiCad 10 project (schematic + board) |
| `DESIGN.md` | Full design brief, rail spec, EMI strategy, and the 10-stage roadmap |
| `SCHEMATIC.md` | Stage 3 schematic design + net list (drives capture) |
| `BOM.md` | Bill of materials (functional skeleton → filled during design) |
| `lib/` | Project-specific symbols and footprints |
| `images/` | Renders, photos, hero image |
| `docs/` | Research notes, connector pinout, datasheets, bench measurements |
| `production/` | Fabrication outputs (gerbers, drill, CPL, STEP) |

Refer to the `CHANGELOG.md` for details about updates between versions.

---

## Contributing

Contributions are welcome! Here's how you can get involved:

- Submit pull requests to enhance the design or fix issues.
- Report bugs or problems by opening an issue.

We encourage community collaboration to make this project even better.

---

## About ThisOldScot

<img src="https://github.com/thisoldscot/Dreamcast_PSU/blob/main/images/ThisOldScot_Logo.png" width="200" alt="ThisOldScot logo">

[ThisOldScot](https://thisoldscot.com) enjoys designing and making electronic
products and projects for enthusiasts, from hobbyists to professionals — boards,
sensors, hobby equipment, and anything else that catches my interest. Every
project is designed in-house and built on open-source hardware and software.

---

# Support the team

We :heart: doing research. New hardware (e.g. oscilloscopes, logic analysers,
servos, PCBs) is costly. Feel free to support us and accelerate our research.

Dev | ThisOldScot |
--- | --- |
Patreon | [![Patreon](https://img.shields.io/badge/Patreon-Support-F96854?logo=patreon&logoColor=white)](https://www.patreon.com/cw/thisoldscot) |
Buy me a coffee | <a href="https://www.buymeacoffee.com/thisoldscot"><img src="https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png" height="20px"></a> |
Ko-fi | [![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://www.ko-fi.com/thisoldscot) |

## Follow ThisOldScot

[![TikTok](https://img.shields.io/badge/TikTok-@thisoldscot-000000?logo=tiktok&logoColor=white)](https://www.tiktok.com/@thisoldscot)
[![Instagram](https://img.shields.io/badge/Instagram-@thisoldscot-E4405F?logo=instagram&logoColor=white)](https://www.instagram.com/thisoldscot)
[![YouTube](https://img.shields.io/badge/YouTube-@thisoldscot-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/@thisoldscot)

---

## License

This work is licensed under a Creative Commons Attribution-NonCommercial-ShareAlike
4.0 International License. Read more in the LICENSE file located in this repository.

[![CC BY-NC-SA 4.0][cc-by-nc-sa-image]][cc-by-nc-sa]

[cc-by-nc-sa]: http://creativecommons.org/licenses/by-nc-sa/4.0/
[cc-by-nc-sa-image]: https://licensebuttons.net/l/by-nc-sa/4.0/88x31.png
[cc-by-nc-sa-shield]: https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg

---

**Disclaimer:**

This design is provided "AS IS", without warranty of any kind. Power electronics
drive an irreplaceable vintage console — bench-validate every rail before installing.
In no event will ThisOldScot be liable for any damage arising out of the use or
inability to use the contents of this repository.

> [!WARNING]
> Use responsibly and at your own risk.

---

## Have fun!

Thank you for your support from your fellow makers at ThisOldScot.

Happy Making!
