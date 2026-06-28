# Dreamcast USB-C PD Power Supply — DESIGN

A plug-and-play internal replacement for the Sega Dreamcast's mains PSU. It takes a
single **USB-C Power Delivery** input, negotiates a high-voltage profile from any
compliant charger/power bank, and generates the three rails the Dreamcast mainboard
expects — quietly, efficiently, and with no soldering to the console.

The board is designed to drop into the original PSU bay and mate with the stock
mainboard power connector, so the only user-visible change is "barrel of mains in"
becomes "USB-C cable in".

> **Status: Stage 1 requirements CONFIRMED (2026-06-27).** The rail currents,
> connector, pinout, and mechanical envelope below are confirmed by the user and
> frozen for schematic capture. Remaining engineering notes are called out inline.

---

## 1. Target system — what the Dreamcast needs

The stock Dreamcast PSU delivers three rails plus ground to the mainboard. **Per-rail
design maxima (confirmed):**

| Rail | Nominal | Primary load | Design max current |
|------|---------|--------------|--------------------|
| **+3.3 V** | 3.3 V | SH-4 CPU / PowerVR2 GPU core | **5 A** |
| **+5 V** | 5.0 V | Logic, controller ports, GD-ROM/GDEMU logic, VGA/AV | **5 A** |
| **+12 V** | 12 V | GD-ROM spindle + sled motor | **2 A** |
| **GND** | 0 V | return | — |

These are the **per-rail maxima the board must each tolerate**, not a simultaneous
total. Typical real-world console draw is far lower (~15–20 W); the sum of the maxima
(16.5 + 25 + 24 = **65.5 W**) will not occur at once. The supply is sized so any one
rail can hit its max while the others sit at typical load. See §2.1 for the input power
budget and the PD-contract implication.

**Build coverage (confirmed): accommodate BOTH** an **optical GD-ROM** (real 12 V
spindle/sled load, up to ~2 A) **and an ODE** (GDEMU/MODE/USB-GDROM — 12 V rail
near-idle). The 12 V stage is sized for the full 2 A optical case and must stay safe
**unloaded** when an ODE is fitted (the 12 V rail draws ~0 with a GDEMU — see §3.1 for
the no-load handling). No build-time option needed; one board covers both.

### 1.1 Mainboard power connector — CONFIRMED

- **Connector:** JST **VH series**, housing **VHR-6N** (6-circuit, 3.96 mm pitch). The
  board provides the **mating PCB header** — top-entry **B6P-VH** (or side-entry
  **S6B-VH**, chosen at layout for the bay's cable routing). VH is rated to ~10 A/circuit,
  comfortably covering the 5 A rails.
- **Pinout (looking from the top), pin 1 → pin 6:**

  | Pin | 1 | 2 | 3 | 4 | 5 | 6 |
  |-----|---|---|---|---|---|---|
  | Net | **+3.3 V** | **+5 V** | **GND** | **GND** | **GND** | **+12 V** |

  Three parallel GND pins (3/4/5) carry the combined return — split the 5 A/5 A/2 A
  returns across all three (≈ 4 A/pin worst case, well within rating). Keep the +3.3 V
  (pin 1) and +5 V (pin 2) traces wide/short — these are the high-current outputs.

---

## 2. Architecture

> **Flags rolled (Stage 2 decision).** The two engineering flags from Stage 1 are now
> resolved into the architecture: (1) **don't depend on the optional 12 V PDO** — the
> front end requests the highest *standard* PDO in a **15–20 V window**, so the supply
> is genuinely universal (any modern ≥45 W PD charger works on a plain 3 A cable); and
> (2) **the 12 V rail is now its own synchronous buck**, not a VBUS pass-through, since
> VBUS is 15–20 V. All three rails are regulated bucks → clean, source-independent
> outputs. The 3.3 V rail uses **second-stage LC/ferrite filtering, not an LDO** (a 5 A
> series LDO is impractical).

```
 USB-C  ──►  CYPD3177 BCR  ──►  Vbus (15–20 V) ──┬─► sync buck ──► 12 V @ 2 A ─► LC/ferrite ─►┐
 (PD src)   request 15–20 V      input EMI filter │                                            │  JST
            highest available    + bulk + TVS     ├─► sync buck ──► 5 V  @ 5 A ─► LC/ferrite ─►┤  VH
            PG only on success                    │                                            │  (VHR-6N)
            (rails off if ≤12 V)                  └─► sync buck ──► 3.3 V @ 5 A ─► LC/ferrite ─►┘
                                                                    (low-noise CPU/GPU rail)
```

**Front end — USB-C PD sink (15–20 V window).** Infineon **CYPD3177 "EZ-PD BCR"** — a
standalone, no-firmware PD 3.0 sink whose **Voltage-Min / Voltage-Max** resistor straps
make it request the *highest available PDO inside a window*. Configured **Min = 15 V,
Max = 20 V**: it takes 20 V if offered, else 15 V, and **only asserts power-good (and
thus enables the rails) on a successful contract** — a 12 V-only or 5 V-only source
leaves the rails off, so the console is never brown-out fed. Provides the CC Rd network
and VBUS discharge per spec; current request (≥3 A) set by the I-sink straps. *(Low-cost
alternative: a CH224K trigger requesting fixed 20 V — but it lacks the window/PG-gated
behaviour, so the BCR is preferred for this safety-critical use.)*

> **Why 15–20 V, not 12 V.** Standard PD fixed PDOs are 5 / 9 / **15** / **20 V** (12 V
> is optional). Requiring ≥15 V means any spec-compliant ≥45 W charger qualifies, and at
> **15 V / 3 A = 45 W** it runs on an ordinary (non-e-marked) USB-C cable. Bucking 12 V
> from 15–20 V also gives a properly *regulated* 12 V rail. The trade — the 12 V rail
> costs one more buck instead of a pass-through — is cheap and worth it. The 3.3 V buck's
> worst-case min-on-time is at 20 V in; **Stage 4 checked this and it passes** — t_on =
> 289 ns (262 ns at f_sw,max 630 kHz) vs the AP64501's 100 ns minimum, a 2.6× margin, so
> the full **15–20 V window is kept** (no need to narrow to 15 V).

**Conversion topology — three synchronous bucks from VBUS (15–20 V):**
- **12 V @ 2 A** — sync buck (sized for optical GD-ROM; idles with an ODE).
- **5 V @ 5 A** — sync buck.
- **3.3 V @ 5 A** — sync buck, the noise-sensitive CPU/GPU rail (see §3).

Each rail gets a **second-stage LC / ferrite-bead post-filter** before the VH header.
Use modern integrated-FET synchronous bucks with current limit, thermal shutdown,
soft-start, and **frequency spread-spectrum** for low conducted EMI. Avoid asynchronous
MP1584/LM2596 modules — too noisy and inefficient at these currents.

### 2.1 Input power budget & PD current

Input current = rail power ÷ VBUS ÷ efficiency. Worst case is at the **15 V** end of the
window (highest current); ~90 % buck efficiency:

| Rail | Max out | Input @ 15 V | Input @ 20 V |
|------|---------|--------------|--------------|
| 3.3 V @ 5 A | 16.5 W | ~1.22 A | ~0.92 A |
| 5 V @ 5 A | 25 W | ~1.85 A | ~1.39 A |
| 12 V @ 2 A | 24 W | ~1.78 A | ~1.33 A |

The **sum of maxima (65.5 W)** would be **~4.4 A @ 15 V / ~3.6 A @ 20 V**, but the rails
do **not** all peak together. Design intent: **continuous combined budget ~36–45 W**
(real gameplay + optical GD-ROM, with margin), each rail individually able to reach its
stated max transiently. **45 W @ 15 V = 3 A → standard USB-C cable, no e-marking
needed.** User-facing requirement (Stage 10 label): *"USB-C PD charger, ≥45 W,
15 V or 20 V capable."*

### 2.2 Part selection (candidates)

| Block | Candidate | Why |
|-------|-----------|-----|
| **PD sink** | **Infineon CYPD3177** (EZ-PD BCR) | Standalone, no-firmware; Vmin/Vmax window request; PG-gated rail enable; up to 21 V / 100 W. Purpose-built for "barrel → USB-C PD". |
| **All 3 bucks** | **Diodes AP64501** (3.8–40 V in, **5 A**, sync, **FSS** spread-spectrum, low IQ) | One part across all rails (set V by feedback divider) → BOM/layout reuse; 40 V rating = 2× margin over 20 V VBUS + PD transients; FSS for EMI. |
| 12 V rail alt. | MPS **MP9151** (20 V, 4 A, PG+SS) | If a dedicated, smaller 12 V part is preferred over a derated AP64501. |
| 5 A rail alt. | MPS **MP2349** (24 V, 6.5 A) / **MP2386** (24 V, 8 A) | More headroom on the 5 A rails if thermal margin needs it. |

**Default plan: 3× AP64501** (one BOM line, three feedback-resistor sets). Fsw is
**fixed at 570 kHz** (no RT pin) — verified at Stage 4 to give a comfortable inductor
size (3.3–10 µH) and a 2.6× min-on-time margin at the 20 V→3.3 V worst case. Per-rail
values are taken from DS41980 Rev.5 Table 1 (see `SCHEMATIC.md` §2).

> **AP64501 light-load behaviour (important for the 12 V rail).** The AP64501 is a
> **low-IQ auto-PFM** part (25 µA IQ): as load → 0 it pulse-skips for efficiency, which
> *raises* light-load output ripple. The 5 V and 3.3 V rails are always loaded by the
> console, so PFM there is a feature. **The 12 V rail can be completely unloaded (GDEMU
> install)** — exactly the case that produces light-load ripple/overshoot "spikes". The
> 12 V rail therefore gets dedicated no-load mitigation (preload + clamp + soft-start);
> see **§3.1**. The part has no forced-PWM pin, so we tame it externally rather than
> switching modes.

**Efficiency / thermal sanity check** (per-rail max, 20 V in, ~AP64501 efficiency):

| Rail | P_out | ~η | IC loss |
|------|-------|----|---------|
| 3.3 V @ 5 A | 16.5 W | ~87 % | ~2.5 W |
| 5 V @ 5 A | 25 W | ~91 % | ~2.5 W |
| 12 V @ 2 A | 24 W | ~95 % | ~1.3 W |

Worst case ≈ **2.5 W per IC**, spread across a 50 × 150 mm board with copper-pour
heatsinking + thermal vias → **no fan needed**. All-rails-max would be ~6–7 W total
(transient only). Confirm θ_JA and hot-spot in the closed bay at Stage 8.

---

## 3. Efficiency, noise & interference — the design priorities

This is a power board feeding sensitive analog/RF-adjacent circuitry (video DAC, audio,
high-speed digital), so EMI control is a first-class requirement, not an afterthought.

- **Synchronous bucks** for high efficiency (target ≥ 90 % typical) → less heat, no fan.
- **Spread-spectrum / frequency-dithering** parts where available to smear conducted
  emissions away from sensitive bands.
- **Two-stage filtering per rail:** the buck's own LC output stage + a second
  **ferrite-bead / LC post-filter** to knock down switching ripple and high-frequency
  noise before it reaches the console.
- **Low-noise 3.3 V rail.** At **5 A** a full-rail LDO post-regulator is impractical
  (even 0.5 V drop × 5 A = 2.5 W wasted + heat), so the clean-up here is **second-stage
  LC/ferrite filtering** on the buck output plus tight layout — not a series LDO across
  the whole rail. If bench measurement (Stage 8) shows a *specific* sub-load needs it,
  add a small local LDO/filter at that point of load rather than on the 5 A trunk.
- **Input EMI filter** (common-mode choke + X/Y-style caps as space allows) so the
  board doesn't conduct switching noise back up the USB-C cable.
- **Layout discipline:** minimise switch-node (SW) loop area, tight high-di/dt input
  loops, solid ground pour with stitching vias, keep switchers away from the connector
  and analog-adjacent edges, guard rings / keep-outs under inductors.
- **Protection:** input reverse/over-voltage clamp, per-rail over-current limit (the
  buck's own current limit + sequencing), output over-voltage protection on 3.3 V/5 V
  (a Dreamcast is irreplaceable — an OVP crowbar/clamp is cheap insurance), thermal
  shutdown, and **rail sequencing/soft-start** so the console powers up cleanly and
  never sees a rail out of order.
- **Thermal:** copper pours as heatsinks, thermal vias under the regulators, verify no
  hot-spot exceeds spec at worst-case load in the closed PSU bay.

### 3.1 12 V no-load handling (GDEMU) — REQUIRED

When an ODE (GDEMU/MODE) replaces the optical drive, the **12 V rail draws essentially
zero current**. An auto-PFM buck (AP64501, §2.2) regulating into ~no load pulse-skips,
and a minimum-on-time burst with little load can briefly push the output above 12 V —
the **"power spikes if that supply isn't loaded"** the brief warns about. The Dreamcast
mainboard is irreplaceable, so this is mitigated in **three independent layers**:

1. **Permanent minimum load (preload/bleeder).** A resistor across the 12 V output draws
   a small, constant current so the regulator never sees true zero load and PFM ripple
   stays bounded. Start **R_pre ≈ 470 Ω** (12 V → ~25 mA, ~0.3 W); tune at Stage 8 to the
   smallest value that keeps light-load ripple clean. Costs a little standby power — an
   acceptable trade for a guaranteed-safe rail.
2. **Hard output clamp (OVP).** A TVS / Zener clamp on the 12 V output (**~13–14 V**,
   e.g. SMBJ13A) hard-limits any transient overshoot regardless of load, well below
   anything that could stress the 12 V loads (GD-ROM motor / mods).
3. **Controlled start + ample output cap.** Programmed soft-start and generous 12 V
   output capacitance damp turn-on and load-step overshoot.

Bench-validate the unloaded 12 V rail explicitly at Stage 8 (scope the rail with **no**
12 V load — the GDEMU case — and confirm ripple + peak stay within spec). If the preload
proves insufficient, the fallback is a forced-CCM-capable buck on the 12 V rail only.

### 3.2 User-facing features ("emulate, but better")

Drawing on the reference boards (Robot-Retro outline; RetroSix CleanPower feature set)
and improving on them:

- **Latching power switch (in-line pass-through).** The console's original **latching
  SPST** switch is a straight on/off in the power path (as in the stock PSU). It's wired
  to gate a **P-FET load switch** (Q1): the switch makes/breaks only the signal-level gate
  path while Q1 carries the rail current and softens inrush — same flip-to-power feel,
  but the 25-year-old contacts and the buck input caps are protected. Switch off → rails
  off, the PD sink stays alive for instant restart. *(Confirmed latching by user; can be
  populated as a bare series switch instead — see `SCHEMATIC.md` §4.)*
- **Status LEDs.** Per-rail **power-good "OK" LED** (from each buck's PG / rail-present),
  plus **VIN-present** and **ON** indicators — quick visual diagnosis without a meter.
- **Auxiliary output headers for mods.** Small tap headers on each rail (e.g. **12 V**,
  **5 V**, **3V3**) so mods (fans, ODEs, LEDs, optical-drive emulators) draw from the
  regulated rails instead of being spliced into the console. Aux draw counts against that
  rail's budget; silkscreen the per-rail aux limit.
- **Universal source.** Per §2: any **≥30 W** USB-C PD charger that provides 15 V or 20 V
  (45 W recommended for heavy aux use), on a standard cable — matches/beats the reference
  boards' "30 W+" claim while keeping the 5 A rail headroom.

---

## 4. Mechanical / plug-and-play — CONFIRMED from donor STEP

Outline, mounting holes, and fixed connectors are now **captured exactly** from the
user-supplied solid `mechanical/Dreamcast_PSU_Board.step` (2026-06-27). Full detail and
the coordinate transform live in **`mechanical/MECHANICAL.md`**; summary:

- **Board:** **150 × 50 mm × 1.6 mm**, **25 mm max component height**. Origin = **board
  centre**; **+X = length** (USB-C/inlet end at X = −75, VH/output end at X = +75),
  **+Y = width** (−25 … +25), top view.
- **Outline is NOT a plain rectangle** — it's the stock PSU shape: a 150 × 50 rectangle
  with a **12.5 (X) × 10 (Y) mm notch removed from the inlet-end (−X) / −Y corner**
  (region X ∈ [−75, −62.5], Y ∈ [−15, −25]). The inlet edge is thus 40 mm long. This is
  the Robot-Retro-style drop-in shape that bolts into the stock bay.
- **Mounting holes (M3, Ø3.4):** **2 off**, at **(−58.0, −20.0)** and **(+60.0, −20.0)** —
  the original PSU bosses. Hard placement anchors / keep-outs.
- **VH power header:** **6 holes Ø2.3 at 4.0 mm pitch**, X = +67.5, Y = 1/5/9/13/17/21.
  **Pin 1 (+3.3 V) = Y = 1**; pin 6 (+12 V) = Y = 21. Fixed anchor — reserve clean wide
  output copper at the +X end.
- **On/off switch connector:** **2 holes Ø1.2 at 7.5 mm**, at **(−47.5, −21.5)** and
  **(−47.5, −14.0)**, near the inlet end; drives the soft-enable (§3.2). *Electrical
  pinout / switch type still to confirm — geometry is fixed.*
- **USB-C receptacle** mounts on the **inlet edge (X = −75)**, clear of the corner notch.
- **No mainboard mods:** the original mains PSU is removed and this board takes its
  place, mating the stock VH connection — no cutting, no soldering to the Dreamcast.
- Place the **switching regulators away from the inlet/USB-C edge and toward the centre**,
  keeping their switch-node loops clear of the long board edges; reserve the far end
  around the VH header for clean, wide output copper. (Cf. the Robot-Retro layout: three
  inductors clustered mid-board, VH header on the end — a good template.)
- Silkscreen: rail labels + polarity at the VH header, aux-header limits, status-LED
  legends, and a clear "**USB-C PD — ≥30 W, 15 V/20 V capable**" marking near the inlet.

---

## 5. Project stages (roadmap)

Each stage has a clear exit criterion before moving on.

| # | Stage | Key outputs | Exit criterion |
|---|-------|-------------|----------------|
| **1** | **Requirements & research** ✅ *(done 2026-06-27)* | Rail maxima 3.3 V/5 A · 5 V/5 A · 12 V/2 A; JST VHR-6N pinout; 50×150×25 mm envelope; 12 V PD; optical+ODE | **Resolved** — spec frozen (§1, §4) |
| **2** | **Architecture & part selection** ✅ *(done 2026-06-27)* | 15–20 V PD window (CYPD3177), 3× sync buck (AP64501), topology, BOM v0, efficiency/thermal budget — §2/§2.2 | **Block diagram + key parts agreed** (min-on-time verify carries to Stage 3) |
| **3** | **Schematic capture** ✅ *(done 2026-06-27)* | `SCHEMATIC.md` + `gen_sch.py` + `lib/DreamcastPSU.kicad_sym` → `DreamcastPSU.kicad_sch`, plot in `docs/` | **ERC clean (0/0)**, netlist verified; pin-number verify carries to Stage 5 |
| **4** | **Simulation / paper validation** ✅ *(done 2026-06-28)* | Ripple/loop/thermal estimates, regulator datasheet calcs; DS41980 Table 1 values adopted; min-on-time PASS; load-switch Vgs fix | **Resolved** — numbers within budget (see `SCHEMATIC.md` §2/§4) |
| **5** | **PCB layout** 🔄 *(place+plane+rules done 2026-06-28; routing pending)* | `DreamcastPSU.kicad_pcb` — fit to bay, ground strategy, EMI-aware placement/routing; see `PCB.md` | Fits envelope; passes layout review |
| **6** | **DRC / ERC / review** | Clean DRC + ERC reports, BOM finalised | 0 unwaived violations |
| **7** | **Fabrication outputs** | Gerbers, drill, BOM, CPL/pick-place, STEP, renders → `production/`, `dist/` | Fab package validated |
| **8** | **Prototype build & bench bring-up** | Per-rail bench test, load test, ripple/EMI scope captures, thermal | All rails in spec under load |
| **9** | **In-system validation** | Install in a Dreamcast, functional + soak test (optical & ODE) | Console stable across titles |
| **10** | **Documentation, release & publish** | Final README/DESIGN/BOM, `project.md`, tag, private GitHub push, optional ThisOldScot publish | v1.0.0 tagged & pushed |

---

## 6. Repository layout

```
Dreamcast_PSU/
├─ DreamcastPSU.kicad_pro   # KiCad 10 project
├─ DreamcastPSU.kicad_sch   # schematic (blank — Stage 3)
├─ DreamcastPSU.kicad_pcb   # board (blank — Stage 5)
├─ DESIGN.md                # this file — spec + staged plan
├─ BOM.md                   # bill of materials (skeleton → filled in Stage 2+)
├─ README.md                # project front page
├─ CHANGELOG.md             # version history
├─ project.md               # ThisOldScot publishing manifest
├─ LICENSE                  # CC BY-NC-SA 4.0
├─ lib/                     # project-specific symbols/footprints (sym/fp libs)
├─ images/                  # renders, photos, hero image
├─ docs/                    # research notes, datasheets, connector pinout, measurements
└─ production/              # fab outputs (gerbers/drill/CPL/STEP) — gitignored zips
```

## 7. Working in KiCad

Open `DreamcastPSU.kicad_pro` in **KiCad 10**. Schematic and board are currently
**blank, valid v10 files** ready for Stage 3 onward. Project-specific symbols and
footprints go under `lib/` (add them to the project's symbol/footprint library tables
so the design is self-contained for whoever fabs it).

> **Safety:** this board sits inside a mains-free, USB-C-powered console, but it still
> drives an irreplaceable vintage machine. Bench-validate every rail in isolation
> (Stage 8) **before** the first install. Use responsibly and at your own risk.
