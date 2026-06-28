# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project scaffold: KiCad 10 project (`DreamcastPSU.kicad_pro/.kicad_sch/.kicad_pcb`),
  staged design brief (`DESIGN.md`), BOM skeleton, folder structure, and ThisOldScot
  publishing manifest.
- Stage 1 requirements frozen: rail maxima (3.3 V/5 A, 5 V/5 A, 12 V/2 A), JST VHR-6N
  connector + pinout, 50×150×25 mm bay envelope, optical+ODE support.
- Stage 2 architecture + part selection: USB-C PD front end requests highest PDO in a
  **15–20 V window** (CYPD3177, PG-gated rail enable) instead of the optional 12 V PDO,
  and **all three rails are synchronous bucks** (default 3× Diodes AP64501, spread-spectrum)
  with per-rail LC/ferrite post-filters — no 5 A LDO. Efficiency/thermal budget added (§2).

- Stage 3 schematic design (`SCHEMATIC.md`): block diagram, per-block component plan, and
  net list for the PD front end, three bucks, post-filters, protection, soft power switch,
  status LEDs, aux headers, and the VH output header — the spec capture is built from.
- GDEMU 12 V no-load mitigation (DESIGN §3.1): permanent 470 Ω preload + SMBJ13A OVP clamp
  + slow soft-start, since the AP64501 is auto-PFM and the 12 V rail can be fully unloaded.
- "Emulate but better" features (DESIGN §3.2): soft power switch (reuses the console's
  on/off switch), VIN/ON/per-rail status LEDs, and auxiliary 12 V/5 V/3V3 output headers.

- Donor board STEP (`mechanical/Dreamcast_PSU_Board.step`) + extracted mechanical spec
  (`mechanical/MECHANICAL.md`): exact 150×50×1.6 mm outline with the inlet-corner notch,
  2× M3 mounting holes, the 6-pin VH header, and the 2-pin switch connector positions.
- **Stage 3 schematic captured**: `gen_sch.py` (kiutils, house pattern) + custom symbols
  `lib/DreamcastPSU.kicad_sym` (AP64501, CYPD3177) generate `DreamcastPSU.kicad_sch` —
  **ERC clean (0/0)**, netlist verified, plot in `docs/DreamcastPSU_sch.pdf`. Project
  `sym-lib-table` added. Latching power switch implemented as a P-FET in-line load switch
  (gated by `VBUS_FET_EN` AND the console switch). Datasheet facts folded in: AP64501 has
  no PG pin (rail-OK LEDs run off the rails) and CYPD3177 runs host-less.
- **Board outline + fixed-feature anchors** generated into `DreamcastPSU.kicad_pcb`
  (`gen_pcb.py`): the exact notched 150×50 Edge.Cuts, 2× M3 mounting holes, and **locked
  connector anchors** J1 (USB-C), J2 (VH output) and J5 (switch) registered onto the donor
  holes, with Dwgs.User markers + `+3V3/+12V` labels. Custom 7.5 mm-pitch switch footprint
  `lib/DreamcastPSU.pretty/Switch_2P_P7.50mm.kicad_mod` + project `fp-lib-table`. **VH
  pin1 = +3V3 orientation render-verified** (`docs/DreamcastPSU_outline.png`); DRC shows 0
  real geometry errors (remaining items are expected no-netlist/parity artifacts).
- **Datasheets archived + symbol pinouts verified** against them (AP64501 DS41980 Rev.5,
  CYPD3177 DS 002-25383 Rev.*C + QFN assembly note). CYPD3177 PD window/current now set by
  four config dividers (VBUS_MIN=15 V, VBUS_MAX=20 V, ISNK_COARSE=2 A, ISNK_FINE=+0) per
  the datasheet Table 2/3, replacing the placeholder HPI pull-ups.
- **Stage 4 (paper validation)** against DS41980 Rev.5: per-rail buck component sets
  adopted from Table 1 — FB dividers (115 k/22.1 k → 5 V, 69.8 k/22.1 k → 3.3 V,
  309 k/22.1 k → 12 V), per-rail COMP (Rc·Cc + parallel Cp) and soft-start caps (Eq.7),
  inductors 3.3 µH (5 V & 3V3) / 10 µH (12 V), and output cap raised to **3×22 µF/rail**.
  Min-on-time validated: 20 V→3.3 V t_on = 289 ns ≫ 100 ns spec (2.6× margin) — the
  **15–20 V PD window is kept** (no 15 V cap). Ripple/peak/thermal numbers in budget.

- **Stage 5 PCB layout — first pass** (`PCB.md`, `gen_pcb.py`): all 90 components imported
  from the netlist with full per-pad net assignment; engineered placement by functional
  group (PD front end at the inlet, three bucks across the middle, post-filters + VH at the
  output end — DESIGN §4) via a collision-aware placer (no courtyard overlaps). **4-layer
  stackup** (F.Cu / In1.Cu solid GND plane / In2.Cu power / B.Cu) with GND pours on In1.Cu +
  B.Cu. **Power net class** (wide copper for GND/VBUS/VIN_SW/rails) + design rules (0.2 mm
  thermal-via holes, fine-pitch mask) and a `DreamcastPSU.kicad_dru` for the USB-C/QFN
  fine-pitch parts. Render at `docs/DreamcastPSU_pcb_top.png`. IC footprints assigned in the
  schematic (AP64501 → SOIC-8-1EP ThermalVias, CYPD3177 → QFN-24-1EP ThermalVias). DRC: 0
  placement-caused geometry errors; residual is unconnected (routing pending) + standard
  fine-pitch USB-C/QFN DRC noise (geometry verified, 0.2 mm gaps). Routing is the next phase.

### Changed
- PD strategy moved from a 12 V contract + 12 V pass-through to a 15–20 V window with a
  regulated 12 V buck, for source-independence on standard cables (resolves the Stage 1
  engineering flags).
- Mechanical (§4) upgraded from the approximate 50×150 envelope to the **exact donor-STEP
  geometry** (centre-origin coords, notched outline, real hole/connector positions);
  closes the §4 `[CAPTURE]` items (only the switch electrical pinout remains open).
- Board outline target set to **replicate the stock Dreamcast PSU PCB** (Robot-Retro-style)
  to reuse the original mounting holes + on/off switch connector; min PD source relaxed to
  ≥30 W (15 V/20 V) to match real console draw + the reference boards.

### Fixed
- **AP64501 symbol pin order** corrected against DS41980 Rev.5: pins 4/5/6 were
  FB/COMP/SS (provisional) — actual is **SS/FB/COMP**. Buck netmap updated so SS/FB/COMP
  caps/dividers land on the right pads.
- **CYPD3177 symbol** rebuilt to the real 24-QFN pinout (DS 002-25383 Rev.*C). The
  provisional symbol (reconstructed from app notes) had most pins wrong — e.g. VBUS_IN
  was 4 (really 18), VBUS_FET_EN 12 (really 3), FAULT 14 (really 9), CC2 18 (really 14).
  Front-end re-wired: VBUS_IN straight from VBUS_FILT (dropped the lossy 1k series),
  FAULT LED flipped to active-HIGH, `VBUS_CHIP` net removed.
- **Load switch redesigned (Stage 4)** per DS 002-25383: `VBUS_FET_EN` is a slew-rate-
  controlled PFET gate driver, so Q1 (now a 40 V **DMP4015SFG**) is driven directly with
  the console switch in series in the gate line, and a 15 V zener (**D6, BZT52C15**) clamps
  Q1's Vgs inside ±20 V at 20 V VBUS. **Removed Q2 (2N7002)** — its gate previously saw the
  full 20 V VBUS (at the 2N7002 ±20 V Vgs abs-max) and it defeated the IC's soft-start.
