---
# ThisOldScot project manifest — single source of truth for cross-platform publishing.
# Drive it with: python F:/App_Development/_standards/publisher/tos_publish.py <command> Dreamcast_PSU
# Validated against publisher/schema.json. Comments are preserved on round-trip save.
schema: 1
id: dreamcast-psu
title: Dreamcast USB-C PD Power Supply
kind: project
status: prototype                # complete | in_progress | prototype | archived
brand: thisoldscot
summary: >
  A plug-and-play internal replacement PSU for the Sega Dreamcast that runs the
  console from a single USB-C Power Delivery input — efficient, low-noise, no
  mainboard soldering.
license: CC BY-NC-SA 4.0

github: https://github.com/thisoldscot/Dreamcast_PSU
visibility: private              # private until the design is ready to share

# Filled in automatically by the publisher after the first website push.
website:
  id:
  url:

model_3d:
  inline: true
  url:

# Each entry is "Label | Value"; rendered into the site spec strip.
specs:
  - Input | USB-C PD, >=30 W, 15 V or 20 V capable (45 W for heavy aux)
  - Output rails | +3.3 V @ 5 A / +5 V @ 5 A / +12 V @ 2 A
  - Connector | JST VH (VHR-6N), mates B6P-VH
  - PD sink | CYPD3177 (15-20 V window, PG-gated)
  - Regulators | 3x AP64501 synchronous buck (spread-spectrum)
  - Topology | Synchronous buck + multi-stage EMI filtering
  - 12 V rail | GDEMU-safe (preload + OVP clamp, no-load spike-proof)
  - Envelope | 50 x 150 x 25 mm, replicates stock PSU outline (drop-in)
  - Extras | Status LEDs + aux 12V/5V/3V3 output headers
  - Drive support | Optical GD-ROM and ODE (GDEMU)
  - Install | Plug-and-play, reuses original mounts + on/off switch
  - Design tool | KiCad 10

categories: [Electronics]
tags: [dreamcast, sega, usb-c, power-delivery, pcb, retro, kicad, psu]

# Paths are relative to the repo root.
featured_image: images/DreamcastPSU.png
gallery: []
model_files: []                  # STEP/STL/3MF
print_files: []                  # gerbers/zips/other downloadables

materials: []
print_instructions: ""
print_settings: []

affiliate_disclosure: >
  As an Amazon Associate I earn from qualifying purchases. Links below may be
  affiliate links that support ThisOldScot at no extra cost to you.
affiliate_links: []

related: []

platforms:
  website:     { enabled: true }
  thingiverse: { enabled: false, id: , url: }
  printables:  { enabled: false, id: , url: }
  makerworld:  { enabled: false, id: , url: }
---

# Dreamcast USB-C PD Power Supply

A plug-and-play internal power supply that replaces the Sega Dreamcast's original
mains PSU with a single **USB-C Power Delivery** input. It negotiates a high-voltage
profile from any compliant USB-C source and generates the console's **+3.3 V**,
**+5 V**, and **+12 V** rails — efficiently and with low electrical noise.

Designed in KiCad 10 to drop into the original PSU bay and mate with the stock
mainboard connector, with a focus on efficiency (synchronous regulation, no fan) and
EMI control (multi-stage filtering, careful grounding, optional low-noise CPU/GPU
rail). See `DESIGN.md` for the full specification and staged roadmap.
