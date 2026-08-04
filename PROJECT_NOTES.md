# Dreamcast USB-C PD Power Supply — development notes

> Relocated from the shared Claude memory (2026-08-04). Point-in-time observations, not live
> state — verify against current files. Identity + design summary in [CLAUDE.md](CLAUDE.md).

Plug-and-play internal PSU replacing the Sega Dreamcast mains PSU with a single USB-C PD
input → +3.3 V / +5 V / +12 V rails. Priorities: efficiency (synchronous bucks, no fan) +
low noise/EMI (multi-stage filtering, ground strategy). Designed in **KiCad 10**.

**Location:** `F:\App_Development\01_Projects\08_Dreamcast_PSU\Dreamcast_PSU\`. Files:
`DreamcastPSU.kicad_pro/.kicad_sch/.kicad_pcb`, `DESIGN.md`, `BOM.md`, `README.md`,
`CHANGELOG.md`, `project.md` (publishing manifest, id `dreamcast-psu`), `LICENSE`
(CC BY-NC-SA 4.0), `lib/ images/ docs/ production/`.

**Brand:** thisoldscot. **Intended GitHub:** `thisoldscot/Dreamcast_PSU` **PRIVATE**
(manifest `visibility: private`). **Scaffolded + committed locally 2026-06-27; NOT pushed** —
no remote yet (house rule: don't push without explicit go-ahead).

**Stage 1 requirements FROZEN (2026-06-27):** rail maxima **3.3 V @ 5 A, 5 V @ 5 A, 12 V @
2 A** (per-rail maxima, NOT simultaneous; real draw ~15-20 W). Connector **JST VH, housing
VHR-6N** (3.96 mm, 6-pin); board mates **B6P-VH** (top). **Pinout top view pin1→6: +3.3 V,
+5 V, GND, GND, GND, +12 V.** Envelope **50 W × 150 L × 25 H mm**; VH header centre 145 mm
from USB-C inlet edge. Accommodate BOTH optical GD-ROM and ODE.

**Stage 2 DONE (2026-06-27):** PD front end requests the **highest PDO in a 15–20 V window**
via **Infineon CYPD3177 (EZ-PD BCR)** with PG-gated rail enable — universal, runs on a
standard 3 A cable at 15 V/45 W. **All three rails are synchronous bucks** from VBUS (12 V is
a buck, not pass-through). **Default parts: 3× Diodes AP64501** (40 V/5 A sync buck), one BOM
line set by FB dividers. Spec: "USB-C PD ≥45 W, 15 V or 20 V capable."

**Stage 3 DONE (2026-06-27) — schematic captured, ERC clean (0/0).** House pattern:
`gen_sch.py` (kiutils, label-driven netlist, fixed refs — DON'T re-annotate in KiCad,
edit+rerun) + custom `lib/DreamcastPSU.kicad_sym` (AP64501 SO-8EP, CYPD3177 24-QFN) →
`DreamcastPSU.kicad_sch`. Symbol instance path MUST be `/<root-sheet-uuid>` or netlist export
is empty. **AP64501 = SO-8EP, NO PG pin, fixed Fsw** auto-PFM. **CYPD3177 runs host-less.**
Latching power switch wired as in-line P-FET load switch Q1 gated by VBUS_FET_EN AND console
switch J5.

**PCB OUTLINE + ANCHORS DONE (2026-06-27):** `gen_pcb.py` writes the notched 150×50 Edge.Cuts,
2× M3 holes, and LOCKED connector anchors J1(USB-C)/J2(VH)/J5(switch) onto the donor holes
from the STEP geometry. Transform `KX=x+175, KY=−y+105`. KiCad fp rotation (Y-down):
`Rk(deg,x,y)=(x·cos+y·sin, −x·sin+y·cos)`. VH pin1=+3V3 orientation render-verified. Custom
7.5 mm switch fp in `lib/DreamcastPSU.pretty/`.

**PIN NUMBERS VERIFIED (2026-06-28)** from datasheet PDFs (read via PyMuPDF `import fitz`).
**AP64501 (DS41980 Rev.5): 1=BST 2=VIN 3=EN 4=SS 5=FB 6=COMP 7=GND 8=SW 9=EP.** **CYPD3177
(DS 002-25383 Rev.C): 24-QFN rebuilt.** PD window/current set by 4 dividers off VDDD:
**VBUS_MIN=15 V, VBUS_MAX=20 V, ISNK_COARSE=2 A.** ERC 0/0, 87 components.

**STAGE 4 DONE — paper validation (2026-06-28).** Read full AP64501 DS41980 Rev.5. Key specs:
**Fsw=570kHz fixed, Vref=0.8V, t_on(min)=100ns.** (1) **MIN-ON-TIME PASS:** 20V→3.3V →
t_on=289ns ≫ 100ns = 2.6× margin → **15–20 V window KEPT, PD NOT capped at 15 V.** (2)
Adopted DS41980 Table 1 sets: FB **115k/22.1k→5 V, 69.8k/22.1k→3.3 V, 309k/22.1k→12 V**;
**L=3.3µH (5 V & 3V3), 10µH (12 V)**; per-rail COMP; output cap raised to 3×22µF/rail. (3)
**LOAD-SWITCH Vgs FIX:** VBUS_FET_EN is a slew-rate-controlled PFET gate driver — **removed
Q2 (2N7002)** (its gate saw 20 V at abs-max AND defeated soft-start). Now Q1 driven directly;
console switch J5 in series in the gate line; **Q1 = DMP4015SFG (40 V P-ch)**; **D6 =
BZT52C15 15 V zener clamps Q1 Vgs.** ERC 0/0, 90 components.

**STAGE 5 FIRST PASS — place+plane+rules (2026-06-28).** User chose **4-layer** + "place/plane/
rules now, route interactively later". `gen_pcb.py` rewritten: re-exports netlist via
kicad-cli, per-pad net assignment, **collision-aware placer** (spiral search, courtyard
table) → engineered groups (inlet PD → 3 bucks mid → post-filter/VH out). **4-layer** (KiCad10
ordinals F=0,In1=4,In2=6,B=2; In1=solid GND plane). IC footprints with thermal-via EP pads.
Netclasses in .kicad_pro (Default + Power 0.6mm track); rules min_through_hole=0.2 (allows
0.2mm IC EP thermal vias); `DreamcastPSU.kicad_dru` relaxes intra-J1/U1 clearance. 92 fps, 57
nets, 2 zones. **DRC: 0 placement geometry errors**; residual = 182 unconnected (routing
pending) + 45 fine-pitch USB-C/QFN items (a connector's OWN 0.5mm pads — verified 0.2mm copper
gap, manufacturable; kicad-cli over-reports "actual 0.000", not a real short). NEXT:
interactive routing (tight switch loops, wide Power copper, In2 power pours, GND stitching) →
Stage 6.

**Mechanical CAPTURED from donor STEP (2026-06-27):** user supplied `Dreamcast_PSU_Board.step`;
extracted to `mechanical/MECHANICAL.md`. Origin = board CENTRE. **150×50×1.6 mm**, rectangle
with a **12.5×10 mm notch** cut from the inlet/−Y corner. **2× M3 mounting holes Ø3.4 at
(−58,−20) & (+60,−20).** VH 6-pin Ø2.3 @4 mm pitch, X=+67.5. On/off switch connector = 2
holes Ø1.2 @7.5 mm at (−47.5,−21.5)&(−47.5,−14). Only OPEN mechanical item: switch electrical
pinout/type (geometry fixed).

**References the user supplied (docs/REFERENCES.md):** Robot-Retro = board SHAPE (replicate
stock PSU outline to reuse mounting holes → true drop-in); RetroSix CleanPower = feature set
(status LEDs, aux outputs). **GDEMU 12 V no-load issue handled:** AP64501 is auto-PFM, so the
unloaded 12 V rail gets 470 Ω preload + SMBJ13A OVP clamp + slow soft-start.

Follows the standards folder structure + the tos-publish `project.md` manifest convention.
