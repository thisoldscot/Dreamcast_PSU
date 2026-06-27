# Dreamcast USB-C PD PSU — Bill of Materials

> **Skeleton.** Reference designators, exact parts, and quantities are filled in during
> Stage 2 (part selection) and finalised at Stage 6. Values below are placeholders that
> capture the *intended function block*, not committed parts.

## Functional blocks

| Block | Function | Candidate parts **[TBD]** |
|-------|----------|---------------------------|
| **PD sink** | Negotiate 12 V from USB-C PD source (optional 15/20 V fallback, TBD Stage 2) | Infineon CYPD3177 (EZ-PD BCR) / HUSB238 / CH224K |
| **USB-C** | Input receptacle + CC/Rd network + VBUS discharge | USB-C 16-pin power receptacle |
| **Input EMI filter** | Common-mode choke + bulk + pi filter | CM choke, low-ESR bulk electrolytic/poly, MLCCs |
| **Input protection** | Reverse / over-voltage clamp, fuse / e-fuse | TVS, P-FET ideal-diode or e-fuse, resettable fuse |
| **12 V rail** | Filtered pass-through of negotiated VBUS, **2 A** (optical GD-ROM) | ferrite bead, bulk cap, MLCCs |
| **5 V buck** | Synchronous step-down 12 V → 5 V **@ 5 A** | TPS56x2x / MP2316 / MP8869-class sync buck + L + Cout |
| **3.3 V buck** | Synchronous step-down → 3.3 V **@ 5 A** (CPU/GPU) | 4–6 A sync buck + L + Cout + 2nd-stage LC/ferrite |
| **Per-rail post-filter** | Ferrite/LC second stage for ripple/EMI | ferrite beads, MLCCs, small inductors |
| **Output protection** | OVP clamp/crowbar on 3.3 V & 5 V, sequencing | TVS / OVP supervisor, soft-start network |
| **Mainboard connector** | Mate to stock Dreamcast power connector | **JST B6P-VH** (top entry) / **S6B-VH** (side), 3.96 mm, mates VHR-6N |
| **Indicators** | Power-good / rail LEDs (optional) | LEDs + resistors |

### Confirmed connector pinout (VH header, top view, pin 1→6)
`1 = +3.3 V` · `2 = +5 V` · `3 = GND` · `4 = GND` · `5 = GND` · `6 = +12 V`

## Notes
- **Rail maxima (frozen, `DESIGN.md` §1):** 3.3 V @ 5 A, 5 V @ 5 A, 12 V @ 2 A — size
  inductors, FET current limits, and copper for these. Not simultaneous; continuous
  combined budget ~36–45 W (see §2.1).
- Cap voltage ratings: 12 V nodes ≥ 25 V (PD transients); derate MLCCs for DC bias.
- Prefer automotive/industrial-grade synchronous regulators with spread-spectrum for
  the lowest conducted EMI.
- Keep a `production/` CPL/pick-place export in sync with this BOM at fabrication.
