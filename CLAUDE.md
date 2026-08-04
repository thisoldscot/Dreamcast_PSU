# Dreamcast USB-C PD Power Supply

Plug-and-play internal PSU replacing the Sega Dreamcast mains PSU: a single USB-C PD input
→ +3.3 V / +5 V / +12 V rails. Priorities: efficiency (synchronous bucks, no fan) + low
noise/EMI. Designed in **KiCad 10**, 4-layer.

## Brand / repo
ThisOldScot — **CC BY-NC-SA 4.0**, intended repo `thisoldscot/Dreamcast_PSU` **PRIVATE**.
**Scaffolded + committed locally 2026-06-27; NOT pushed** — no remote yet (house rule: no push without go-ahead). When ready:
`& "C:\Program Files\GitHub CLI\gh.exe" repo create Dreamcast_PSU --private --source . --remote origin --push`.

@../../../_standards/brands/thisoldscot.md

## Design
- **PD front end** = Infineon CYPD3177 (EZ-PD BCR), host-less, requests highest PDO in a 15–20 V window (universal, runs on a 3 A/15 V/45 W cable).
- **3× Diodes AP64501** synchronous bucks (SO-8EP) from VBUS → the three rails; per-rail LC/ferrite post-filter. FB dividers set each rail.
- **Soft power switch** = P-FET load switch Q1 (DMP4015SFG) driven directly by CYPD3177 `VBUS_FET_EN` with the console switch J5 in series in the gate line; BZT52C15 zener clamps Vgs.
- Connector = JST VH B6P-VH, pinout pin1→6 = +3.3 V, +5 V, GND, GND, GND, +12 V. Envelope 150 × 50 × 25 mm, mechanical captured from a donor `.step`.

## Toolchain (IMPORTANT)
House pattern is `gen_sch.py` (kiutils, label-driven, fixed refs — DON'T re-annotate) + `gen_pcb.py` (pcbnew). But the **PCB is now hand-placed/planned** — verify before regenerating; prefer surgical pcbnew-API edits. Custom symbols/footprints in `lib/`. Verify with `kicad-cli sch erc` / `pcb drc`.

Full stage-by-stage history (Stages 1–5, datasheet facts, DRC notes): see [PROJECT_NOTES.md](PROJECT_NOTES.md). Point-in-time — verify against current files.
