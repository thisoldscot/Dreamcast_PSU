# Reference boards & prior art

Two existing commercial Dreamcast USB-C PD power boards inform this design. We aim to
match their plug-and-play convenience and **improve** on noise, the unloaded-12 V case,
and mod support.

## 1. Robot-Retro (Robot_Retro) — board shape reference
- Long, narrow PCB that **drops straight into the stock PSU bay**, reusing **all the
  original PSU mounting holes** and the **on/off switch connector**. USB-C tab at one
  end, three buck converters (5 V0 / 12 V0 / 3V3, each with its own inductor) clustered
  mid-board, and the **6-pin VH power connector** at the far end.
- **What we take:** the outline / drop-in mounting strategy — replicate the original PSU
  PCB outline so it bolts in and the console switch plugs in (DESIGN §4).

## 2. RetroSix "Dreamcast CleanPower" (Rev 0.9a) — feature reference
- "Power your Dreamcast from any **30 W+** USB-C charger" (25 W min). No soldering /
  cutting / 100 % reversible / drop-in.
- Three outputs **5 V0, 12 V, 3V3**; status LEDs (**VIN, ON, 3V3, 5V0, 12V, GND**) and
  per-rail **SHORT / OK** indicators; **auxiliary outputs** (12 V 2 A, 5 V0 2 A, 3V3
  500 mA) for mods; protection: **short / thermal / over- / under-volt**.
- 6-pin power-to-Dreamcast header pinout (matches ours): **3V3 · 5V0 · GND · GND · GND · 12V**.
- **What we take:** status-LED + per-rail OK indication, auxiliary rail headers, the
  ≥30 W universal-charger positioning, and the protection feature set (DESIGN §3.2).

## How we improve on both
- **15–20 V PD window with PG-gated enable** (CYPD3177) — universal on a standard cable,
  rails stay off for an inadequate source.
- **Spread-spectrum synchronous bucks + two-stage per-rail filtering** for lower EMI into
  the console's video/audio.
- **Explicit GDEMU 12 V no-load handling** (preload + OVP clamp + slow soft-start) —
  directly addresses the "unloaded 12 V can spike" failure mode (DESIGN §3.1).

> Reference product images were supplied by the user (Robot-Retro photo; RetroSix
> CleanPower marketing render). Not redistributed here — descriptive notes only.
