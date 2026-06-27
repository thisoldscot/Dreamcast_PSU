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
