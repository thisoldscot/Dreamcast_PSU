# Dreamcast USB-C PD PSU — PCB LAYOUT (Stage 5)

Authoritative record of the board layout. Like the schematic, the board is **generated**
by `gen_pcb.py` (kiutils, house pattern) from the schematic netlist — do **not** hand-move
footprints in KiCad and expect it to survive a re-run; edit `gen_pcb.py` and re-run, then
do interactive **routing** in KiCad (the one step left to a human).

> **Status — Stage 5 first pass (2026-06-28): PLACE + PLANE + RULES done; routing pending.**
> All 90 components imported from `build_netlist.net` with full per-pad net assignment,
> engineered placement by functional group, 4-layer stackup with GND planes, net classes
> and design rules set. Render: `docs/DreamcastPSU_pcb_top.png`. Detailed copper routing is
> the next (interactive) phase.

---

## 1. Board & stackup

- **Outline:** exact donor-STEP notched **150 × 50 mm × 1.6 mm** (Edge.Cuts), notch at the
  inlet/−Y corner. 2× M3 mounting holes at the donor bosses **(−58, −20)** and **(+60, −20)**.
- **4-layer** (KiCad 10 ordinals F=0, In1=4, In2=6, B=2):

  | Layer | Use |
  |-------|-----|
  | **F.Cu** | components + critical switch-node / short routing |
  | **In1.Cu** | **solid GND plane** — the EMI return reference (DESIGN §3) |
  | **In2.Cu** | power distribution (VIN_SW + output-rail pours, filled at routing) |
  | **B.Cu** | routing + GND fill |

  GND copper pours are placed on **In1.Cu (solid)** and **B.Cu** now; rail/power pours on
  In2.Cu are added during routing.

## 2. Fixed anchors (LOCKED on donor holes)

| Ref | Part | Position (STEP) | Notes |
|-----|------|-----------------|-------|
| J1 | USB-C receptacle | inlet edge X=−75 | mouth faces outward; nudged 0.6 mm in for edge clearance |
| J2 | JST VH B6P-VH 1×6 | X=+67.5, pin1=+3V3 @ Y=1 | mates stock VHR-6N; render-verified pin1 |
| J5 | on/off switch 2-pin | (−47.5, −14) | 7.5 mm donor pitch |
| H1, H2 | M3 | (−58,−20), (+60,−20) | original PSU bosses |

## 3. Placement strategy (left → right, DESIGN §4)

```
inlet edge                                                              output end
[USB-C J1]→[input filter F1/FB1/C1/C2/D1]→[PD sink U1 + cfg R/C]→[load switch Q1/D6]
   →[buck U2 5V | U3 3V3 | U4 12V  — SOIC-8EP + 12mm inductor each, FB/COMP/SS below]
      →[post-filters FB*o+C3x | OVP D3/D4/D5 | preload R20]→[VH header J2 | aux J6/7/8]
status-LED strip (D10–D14 + R30–34) along the top edge.
```

- Bucks centred at STEP **x = −25, 0, +25** with their inductors directly above (y=+13) and
  the small-signal FB/COMP/SS passives **below** the IC (away from the switch node — good EMI
  practice). Input/bulk caps on the VIN_SW side.
- PD front end kept at the inlet; clean wide output copper reserved at the +X (VH) end.
- Placement is **collision-aware** (no courtyard overlaps) but a **loose first pass** — tighten
  the switch-node loops, cap placement and connector copper interactively before routing.

## 4. Net classes & design rules

- **Default:** 0.2 mm track / 0.2 mm clearance / 0.6 mm via (0.3 drill).
- **Power** (track 0.6 mm, via 0.8/0.4 mm) assigned by pattern to **GND, VBUS\*, VIN_SW,
  +5V0\*, +3V3\*, +12V0\***. Widen further on the 5 A rails / VH fan-out at routing.
- **Rules:** min through-hole **0.2 mm** (allows the IC EP thermal vias), min hole-to-hole
  0.2 mm, fine-pitch solder-mask web allowed.
- **`DreamcastPSU.kicad_dru`:** relaxes intra-footprint clearance for the 0.5 mm-pitch USB-C
  (J1) and QFN (U1) — qualified standard parts.

## 5. DRC status (pre-routing)

`kicad-cli pcb drc` → **0 placement-caused geometry errors** (no courtyard overlaps, no
real shorts). Residual:

- **182 unconnected** — expected; routing is the next phase.
- **45 fine-pitch items confined to J1 (USB-C) and U1 (QFN)** — clearance / solder-mask-
  aperture / "short" reports between each connector's **own** 0.5 mm-pitch pads. Geometry
  verified correct (**0.2 mm copper gaps**, manufacturable); these are standard fine-pitch
  DRC noise on qualified parts, to be **DRC-excluded** during the GUI routing/review pass.

## 6. Next (routing phase, interactive KiCad)

1. Route the high-di/dt switch-node loops tight (SW→inductor→output cap), minimise loop area.
2. Wide Power-class copper for VBUS_FILT→Q1→VIN_SW and each rail to the VH header; pour
   In2.Cu power planes; stitch GND vias around switch nodes and along the board edge.
3. Keep the 3.3 V (CPU/GPU) rail and its post-filter quiet; guard under inductors.
4. Re-run DRC, add exclusions for the J1/U1 fine-pitch items, finalise → Stage 6.
