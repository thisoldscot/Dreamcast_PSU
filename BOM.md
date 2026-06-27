# Dreamcast USB-C PD PSU — Bill of Materials

> **Skeleton.** Reference designators, exact parts, and quantities are filled in during
> Stage 2 (part selection) and finalised at Stage 6. Values below are placeholders that
> capture the *intended function block*, not committed parts.

## Functional blocks

| Block | Function | Candidate parts **[TBD]** |
|-------|----------|---------------------------|
| **PD sink** | Negotiate 12 V (fallback 5 V) from USB-C PD source | Infineon CYPD3177 (EZ-PD BCR) / HUSB238 / CH224K |
| **USB-C** | Input receptacle + CC/Rd network + VBUS discharge | USB-C 16-pin power receptacle |
| **Input EMI filter** | Common-mode choke + bulk + pi filter | CM choke, low-ESR bulk electrolytic/poly, MLCCs |
| **Input protection** | Reverse / over-voltage clamp, fuse / e-fuse | TVS, P-FET ideal-diode or e-fuse, resettable fuse |
| **12 V rail** | Filtered pass-through of negotiated VBUS | ferrite bead, bulk cap, MLCCs, (downsize if ODE-only) |
| **5 V buck** | Synchronous step-down 12 V → 5 V @ ~2 A | TPS563xx / MP2315-class sync buck + L + Cout |
| **3.3 V buck** | Synchronous step-down → 3.3 V @ ~2 A (CPU/GPU) | sync buck + L + Cout (+ optional low-noise LDO) |
| **Per-rail post-filter** | Ferrite/LC second stage for ripple/EMI | ferrite beads, MLCCs, small inductors |
| **Output protection** | OVP clamp/crowbar on 3.3 V & 5 V, sequencing | TVS / OVP supervisor, soft-start network |
| **Mainboard connector** | Mate to stock Dreamcast power connector | **[CONFIRM connector PN/pinout]** |
| **Indicators** | Power-good / rail LEDs (optional) | LEDs + resistors |

## Notes
- Current ratings, inductor values, and capacitor voltages depend on the negotiated PD
  voltage and the confirmed per-rail budgets in `DESIGN.md` §1 — do not order until
  Stage 1 **[CONFIRM]** items are resolved.
- Prefer automotive/industrial-grade synchronous regulators with spread-spectrum for
  the lowest conducted EMI.
- Keep a `production/` CPL/pick-place export in sync with this BOM at fabrication.
