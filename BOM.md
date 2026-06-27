# Dreamcast USB-C PD PSU — Bill of Materials

> **Skeleton.** Reference designators, exact parts, and quantities are filled in during
> Stage 2 (part selection) and finalised at Stage 6. Values below are placeholders that
> capture the *intended function block*, not committed parts.

## Functional blocks

| Block | Function | Candidate parts **[TBD]** |
|-------|----------|---------------------------|
| **PD sink** | Request highest PDO in 15–20 V window; PG-gated rail enable | **Infineon CYPD3177** (EZ-PD BCR). Alt: CH224K (fixed 20 V, no PG gating) |
| **USB-C** | Input receptacle + CC Rd network + VBUS discharge | USB-C 16-pin power receptacle |
| **Input EMI filter** | Common-mode choke + bulk + pi filter | CM choke, low-ESR bulk electrolytic/poly (≥25 V), MLCCs |
| **Input protection** | Over-voltage clamp + fuse / e-fuse (USB-C is polarity-safe) | TVS (~24 V clamp), resettable fuse / e-fuse |
| **12 V buck @ 2 A** | Sync step-down 15–20 V → 12 V (optical GD-ROM; idles w/ ODE) | **AP64501** (derated). Alt: MPS MP9151 (20 V/4 A) |
| **5 V buck @ 5 A** | Sync step-down 15–20 V → 5 V | **AP64501**. Alt: MP2349 (24 V/6.5 A) |
| **3.3 V buck @ 5 A** | Sync step-down 15–20 V → 3.3 V (CPU/GPU) | **AP64501** + 2nd-stage LC/ferrite. Alt: MP2349 |
| **Per-rail post-filter** | Ferrite/LC second stage for ripple/EMI | ferrite beads (rated > rail Imax) + MLCCs, one stage per rail |
| **12 V no-load (GDEMU)** | Permanent preload + hard OVP clamp + slow SS | **R 470 Ω/0.5 W preload** + **SMBJ13A TVS** on +12 V; larger SS cap (DESIGN §3.1) |
| **Output protection** | OVP clamp on 3.3 V & 5 V, soft-start sequencing | TVS clamps (~3.6 V / ~5.6 V), buck SS pins |
| **Soft power switch** | Console on/off switch → master EN gate | 2-pin switch connector + pull/RC debounce **[CONFIRM pinout]** |
| **Status LEDs** | VIN, ON, per-rail power-good | 5× LED + resistors (VIN, ON, 3V3/5V/12V OK) |
| **Aux output headers** | Regulated rail taps for mods | 12 V (≤2 A), 5 V (≤2 A), 3V3 (≤0.5 A) pin headers |
| **Mainboard connector** | Mate to stock Dreamcast power connector | **JST B6P-VH** (top entry) / **S6B-VH** (side), 3.96 mm, mates VHR-6N |

### Confirmed connector pinout (VH header, top view, pin 1→6)
`1 = +3.3 V` · `2 = +5 V` · `3 = GND` · `4 = GND` · `5 = GND` · `6 = +12 V`

> Reference designators + per-block values are detailed in `SCHEMATIC.md`.

## Notes
- **Rail maxima (frozen, `DESIGN.md` §1):** 3.3 V @ 5 A, 5 V @ 5 A, 12 V @ 2 A — size
  inductors, FET current limits, and copper for these. Not simultaneous; continuous
  combined budget ~36–45 W (see §2.1).
- **VBUS is 15–20 V** (CYPD3177 window): input-side caps ≥ 25 V (≥ 35 V preferred for
  PD transients); the 12 V rail's pre-buck nodes share VBUS rating. Derate MLCCs for DC bias.
- **Default: one buck part (AP64501) across all three rails**, set by feedback dividers
  → single BOM line, three R-divider sets. Inductors ~2.2–4.7 µH (per Fsw), shielded,
  rated > 6 A sat for the 5 A rails. Verify 20 V→3.3 V min-on-time before locking Fsw.
- Prefer spread-spectrum (FSS) regulators for the lowest conducted EMI.
- Keep a `production/` CPL/pick-place export in sync with this BOM at fabrication.
