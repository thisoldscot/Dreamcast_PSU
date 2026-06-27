# Dreamcast USB-C PD PSU — SCHEMATIC (Stage 3)

The authoritative schematic design: block diagram, per-block component plan, and the
net list that `DreamcastPSU.kicad_sch` is captured from. Component **values are the
starting design** — final values/footprints are confirmed against the part datasheets
during capture and at simulation (Stage 4). Reference designators here are the intended
schematic refs (fixed, so sch/PCB/BOM stay in sync).

> Builds on `DESIGN.md`: rails 3.3 V/5 A · 5 V/5 A · 12 V/2 A; VBUS 15–20 V from a
> CYPD3177 PD sink; 3× AP64501 sync bucks; 12 V no-load mitigation (§3.1); soft power
> switch, status LEDs, aux headers (§3.2).

---

## 0. Net summary

| Net | Description |
|-----|-------------|
| `VBUS` | PD-negotiated 15–20 V rail (post-input-filter: `VIN_SW`) |
| `VIN_SW` | filtered VBUS feeding the three bucks' VIN |
| `+3V3` `+5V0` `+12V0` | regulated output rails (pre-post-filter) |
| `+3V3_O` `+5V0_O` `+12V0_O` | post-filter rail at the VH header / aux |
| `EN_MASTER` | soft-power enable (from on/off switch) gating all bucks |
| `PG_3V3` `PG_5V0` `PG_12V` | per-buck power-good |
| `CC1` `CC2` | USB-C configuration channels |
| `GND` | common ground (single pour) |

---

## 1. USB-C input + PD sink (CYPD3177)

```
USB-C(J1) VBUS ─┬─ F1 ─┬─ L1(CMC) ─┬─ VIN_SW ──► to all bucks
                │       │           └─ C1‖C2 bulk + D1 TVS(SMBJ22A) ─ GND
                │       └─ (input pi)
         CC1/CC2 ──► U1 CYPD3177 (CC, Rd, Vmin/Vmax straps, ISINK strap)
                      U1.VBUS_DET ← VBUS ; U1.PG → EN_MASTER gate ; VBUS_C_CTRL/discharge
```

| Ref | Part | Notes |
|-----|------|-------|
| **J1** | USB-C receptacle, 16-pin power | CC1/CC2 to U1; VBUS to input; SBU/D± n.c. |
| **U1** | **CYPD3177** EZ-PD BCR | Vmin strap = 15 V, Vmax strap = 20 V; ISINK strap ≥ 3 A; provides CC Rd + VBUS discharge FET drive. PG/▢ asserted only on valid contract. |
| **F1** | resettable fuse / e-fuse | input over-current; rate ~4–5 A |
| **L1** | common-mode choke | conducted-EMI block back up the cable |
| **C1,C2** | bulk input caps, ≥ 35 V | low-ESR; one electrolytic/polymer + MLCC |
| **D1** | TVS SMBJ22A (24 V standoff approx) | clamps PD transients on VBUS |
| **R1..Rn** | CYPD3177 config dividers | Vmin/Vmax/ISINK per datasheet table |

**Behaviour:** U1 requests the highest PDO in [15 V, 20 V]. On success it asserts PG;
the rails are gated by `EN_MASTER` (PG **AND** switch — §4). A 12 V-only / 5 V-only
source → no valid contract → rails stay off.

---

## 2. Buck rails (3× AP64501)

Identical topology per rail; only the feedback divider (and the 12 V preload/clamp)
differs. AP64501: VIN `VIN_SW`, EN ← `EN_MASTER`, FB ← divider, SW → inductor, PG → LED,
SS cap, BST cap, programmable Fsw via RT (~500 kHz default).

```
VIN_SW ─ Cin ─ U[x].VIN   U[x].SW ─ Lx ─┬─ +RAIL ─ Cout ─ GND
EN_MASTER ─ U[x].EN                      ├─ FBdiv (Rtop/Rbot) ─ U[x].FB
U[x].PG ─► PG_RAIL (LED)                 └─ (rail) ─► post-filter (§3)
```

### 2a. +5 V0 @ 5 A — U2 (AP64501)
| Ref | Value |
|-----|-------|
| U2 | AP64501 |
| L2 | ~3.3 µH, Isat > 7 A, shielded |
| C5 (Cin) | 10 µF / 35 V MLCC ×2 |
| C6 (Cout) | 22 µF / 25 V MLCC ×2 |
| R5/R6 (FB) | set 5.0 V (e.g. 100 k / 19.1 k → Vfb 0.8 V) |
| C7 (SS), C8 (BST), R7 (RT) | per datasheet |

### 2b. +3V3 @ 5 A — U3 (AP64501), low-noise CPU/GPU rail
| Ref | Value |
|-----|-------|
| U3 | AP64501 |
| L3 | ~2.2–3.3 µH, Isat > 7 A, shielded |
| C10 (Cin) | 10 µF / 35 V ×2 |
| C11 (Cout) | 22 µF / 25 V ×2 (+ extra bulk; tightest ripple of the three) |
| R10/R11 (FB) | set 3.3 V (e.g. 100 k / 32.4 k) |
| — | **Worst-case 20 V→3.3 V min-on-time** — verify; if marginal cap PD window at 15 V |

### 2c. +12 V0 @ 2 A — U4 (AP64501), GDEMU-safe
| Ref | Value |
|-----|-------|
| U4 | AP64501 |
| L4 | ~6.8–10 µH, Isat > 3.5 A |
| C15 (Cin) | 10 µF / 35 V ×2 |
| C16 (Cout) | 22 µF / 25 V ×2 **+ extra bulk** (damps light-load step) |
| R15/R16 (FB) | set 12.0 V (e.g. 100 k / 7.15 k) |
| **R17 (preload)** | **470 Ω / 0.5 W across +12V0** — permanent min-load (§3.1.1) |
| **D4 (OVP)** | **SMBJ13A TVS** +12V0 → GND — hard clamp (§3.1.2) |
| C17 (SS) | **larger** soft-start cap — slow, controlled 12 V ramp |

---

## 3. Per-rail output post-filter (EMI / ripple)

One LC/ferrite stage per rail between the buck output and the VH header:

```
+RAIL ─ FBx(ferrite bead) ─┬─ +RAIL_O ──► VH header / aux
                            └─ Cpx (10–22 µF MLCC) ─ GND
```
| Rail | Ferrite | Cap |
|------|---------|-----|
| 5 V0 | FB5 (e.g. 600 Ω@100 MHz, ≥ 6 A) | C20 22 µF |
| 3V3 | FB3 (≥ 6 A) | C21 22 µF |
| 12 V0 | FB12 (≥ 3 A) | C22 22 µF |

Ferrites rated **above** the rail's max DC current (don't saturate); choose for HF
attenuation, not a high-Q resonance with Cpx.

---

## 4. Soft power switch + enable logic

```
SW_CONN(J5) ── debounce/pull ──► SW_ON
EN_MASTER = U1.PG  AND  SW_ON          (rails enabled only when contract valid AND switch on)
EN_MASTER ─► U2.EN, U3.EN, U4.EN
```
| Ref | Part | Notes |
|-----|------|-------|
| J5 | 2-pin switch connector | console on/off switch. Position fixed by donor STEP (2 holes Ø1.2 @ 7.5 mm, X=−47.5). **[CONFIRM] electrical pinout / switch type (assume latching).** |
| R20/R21 | pull-up/down + RC debounce | define SW_ON; safe default = off while floating |
| (gate) | small logic / discrete AND | combine PG & SW_ON → EN_MASTER (or wire-AND via open-drain PG + switch pull) |

Switch **off** → EN_MASTER low → all rails off, U1 stays powered (instant restart).

---

## 5. Status LEDs

| Ref | LED | Driven by |
|-----|-----|-----------|
| D10 | VIN present (green) | `VIN_SW` via R |
| D11 | ON (green) | `EN_MASTER` |
| D12 | 5 V0 OK | `PG_5V0` |
| D13 | 3V3 OK | `PG_3V3` |
| D14 | 12 V0 OK | `PG_12V` |

Series resistors sized for ~1–2 mA (low draw). PG LEDs confirm each rail is in
regulation; a dark rail-LED with VIN lit = that buck faulted (over-current hiccup/thermal).

---

## 6. Auxiliary output headers (for mods)

Tap each **post-filter** rail to a small header so mods pull from the regulated supply.
Aux current counts against that rail's budget (silkscreen the limit):

| Ref | Rail | Suggested aux limit |
|-----|------|---------------------|
| J6 | +12V0_O / GND | ≤ 2 A (shared with optical drive) |
| J7 | +5V0_O / GND | ≤ 2 A |
| J8 | +3V3_O / GND | ≤ 0.5 A |

---

## 7. VH power header (output to Dreamcast) — J2

Mates the stock **JST VHR-6N** (board side B6P-VH / S6B-VH). Pinout (top view):

| Pin | 1 | 2 | 3 | 4 | 5 | 6 |
|-----|---|---|---|---|---|---|
| Net | `+3V3_O` | `+5V0_O` | `GND` | `GND` | `GND` | `+12V0_O` |

Pins 1 (+3V3) and 2 (+5V0) are the high-current outputs — wide, short copper. Tie all
three GND pins to the ground pour with multiple vias.

---

## 8. Open items carried into capture
- **CYPD3177** config-resistor exact values (Vmin/Vmax/ISINK) from the datasheet table.
- **AP64501** PG pin availability + exact FB ratios at 0.8 V ref; RT for chosen Fsw.
- **20 V→3.3 V min-on-time** check (U3) — may cap PD window at 15 V.
- **Switch connector (J5)** pinout/type from the donor PSU.
- **Custom KiCad symbols** needed (not in stock libs): CYPD3177, AP64501, USB-C
  receptacle variant, JST VH 6-pin — to live in `lib/`.

## 9. Capture method
Follow the house pattern (cf. Timegrapher_PreAmp): a `gen_sch.py` (kiutils) drives the
schematic from this net list with fixed refs, plus a `lib/DreamcastPSU.kicad_sym` for the
custom parts. Generate with **KiCad closed**, then open, run **ERC**, and plot. Do not
re-annotate in KiCad — edit the generator and re-run so sch/PCB/BOM stay in lockstep.
