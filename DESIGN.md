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
rail can hit its max while the others sit at typical load. See §3.1 for the input power
budget and the PD-contract implication.

**Build coverage (confirmed): accommodate BOTH** an **optical GD-ROM** (real 12 V
spindle/sled load, up to ~2 A) **and an ODE** (GDEMU/MODE/USB-GDROM — 12 V rail
near-idle). The 12 V stage is therefore sized for the full 2 A optical case and simply
runs light when an ODE is fitted; no build-time option needed.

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

```
 USB-C  ──►  PD sink     ──►  Vbus (12 V neg.) ──┬─► 12 V rail  (filter / pass + protection)
 (PD src)    controller       bulk + EMI filter   │
             (negotiate                           ├─► sync buck ──► 5 V  ──► LC/ferrite post-filter
             12 V/15 V/20 V)                       │
                                                   └─► sync buck ──► 3.3 V ──► LC/ferrite + (opt LDO)
                                                                                 └► low-noise CPU/GPU rail
```

**Front end — USB-C PD sink (12 V contract, confirmed).** A standalone PD
sink/negotiator (e.g. Infineon **CYPD3177** "EZ-PD BCR", or an HUSB238 / CH224K-class
sink) requests a **12 V fixed profile**. 12 V lets the 12 V rail be a filtered
pass-through and keeps both buck conversion ratios sane. Includes the CC pull-downs,
Rd, and VBUS discharge the spec requires. The board must **not enable the rails until a
valid 12 V contract is established** (refuse / hold in reset rather than brown-out the
console if the source only offers 5 V — see protection).

> **PD standards note.** 12 V is an *optional* PD fixed PDO (the guaranteed-standard
> fixed voltages are 5 / 9 / 15 / 20 V); most quality multi-voltage chargers and power
> banks do offer it, but not all. The pragmatic plan: target 12 V, and pick a sink
> controller that can be configured to *also* accept **15 V or 20 V** and have the front
> end tolerate it (the 12 V rail would then come from its own buck instead of a
> pass-through). Decide at Stage 2 whether to require a 12 V source or to add that
> higher-voltage fallback. Either way, requirements ship a clear "**12 V-capable USB-C
> PD source required**" label.

**Conversion topology (12 V contract):**
- **12 V rail:** filtered pass-through of VBUS (ferrite/pi filter + bulk cap +
  protection). Sized for the optical-GD-ROM 2 A case; idles when an ODE is fitted.
- **5 V rail:** synchronous buck from 12 V, **5 A**.
- **3.3 V rail:** synchronous buck from 12 V (or cascaded from 5 V to ease the ratio),
  **5 A**. The CPU/GPU rail is the noise-sensitive one — see §3.

Use **modern synchronous buck regulators** (low R_DS(on) integrated FETs) for
efficiency and low ripple. At **5 A per rail** this points at parts in the TI
TPS5450x / TPS56x2x or MPS MP2316/MP8869-class range (4–6 A integrated-FET sync bucks
with current limit and thermal shutdown); confirm exact parts at Stage 2 against the
thermal budget. Avoid the classic asynchronous MP1584/LM2596 modules — too noisy and
inefficient at these currents.

### 2.1 Input power budget & PD current

At a 12 V contract, input current = (rail power ÷ 12 V ÷ efficiency). Worst-case *per
rail* at ~90 % buck efficiency:

| Rail | Max out | Input @ 12 V |
|------|---------|--------------|
| 3.3 V @ 5 A | 16.5 W | ~1.53 A |
| 5 V @ 5 A | 25 W | ~2.31 A |
| 12 V @ 2 A | 24 W (pass-through) | ~2.04 A |

The **sum of maxima (65.5 W ≈ 6.1 A at 12 V)** exceeds what a typical 12 V/3 A (36 W)
PD source provides and approaches the 12 V/5 A (60 W) limit that needs a 5 A-rated
cable — but, as in §1, the rails do **not** all peak together. Design intent:
**continuous combined budget ~36–45 W** (covers real gameplay + optical GD-ROM with
margin), with each rail individually able to reach its stated max transiently. Confirm
the source/cable requirement in the user-facing spec at Stage 10.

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

---

## 4. Mechanical / plug-and-play — CONFIRMED envelope

Board envelope and connector placement are fixed by the PSU bay:

- **Board outline:** **50 mm wide × 150 mm long**, **25 mm max component height**
  (whole bay envelope — keep all parts, the USB-C receptacle, and the VH header under
  25 mm).
- **VH power header:** centre is **145 mm from the inlet (USB-C) edge** along the
  150 mm length — i.e. ~5 mm from the far short edge. **Pin 1 (+3.3 V)** sits **25 mm in
  from the left-hand edge** (looking from the top). The 6 pins at 3.96 mm pitch then
  span x ≈ 25 → 44.8 mm across the 50 mm width. Treat this as a **hard placement
  keep-out / anchor** in layout.
- **Coordinate convention (top view):** origin at the inlet-edge / left corner; **+X =
  along the 150 mm length toward the VH header**, **+Y = across the 50 mm width from the
  left edge**. USB-C receptacle on the **inlet edge (X≈0)**; VH header centre at
  **X ≈ 145 mm**, pin 1 at **Y = 25 mm**.
- **No mainboard mods:** the original mains PSU is removed and this board takes its
  place, mating the stock VH connection — no cutting, no soldering to the Dreamcast.
- Place the **switching regulators away from the inlet/USB-C edge and toward the centre**,
  keeping their switch-node loops clear of the long board edges; reserve the far end
  around the VH header for clean, wide output copper.
- Mounting: locate hole positions from the bay's mounting bosses (capture exact
  positions when the donor PSU is measured; add to this section before layout).
- Silkscreen: rail labels + polarity at the VH header, and a clear "**USB-C PD —
  12 V-capable source required**" marking near the inlet.

---

## 5. Project stages (roadmap)

Each stage has a clear exit criterion before moving on.

| # | Stage | Key outputs | Exit criterion |
|---|-------|-------------|----------------|
| **1** | **Requirements & research** ✅ *(done 2026-06-27)* | Rail maxima 3.3 V/5 A · 5 V/5 A · 12 V/2 A; JST VHR-6N pinout; 50×150×25 mm envelope; 12 V PD; optical+ODE | **Resolved** — spec frozen (§1, §4) |
| **2** | **Architecture & part selection** | Chosen PD sink IC, buck ICs, topology, BOM v0, efficiency & thermal budget | Block diagram + key parts agreed |
| **3** | **Schematic capture** | `DreamcastPSU.kicad_sch` — PD front end, EMI filter, bucks, protection, connector | ERC clean; design review |
| **4** | **Simulation / paper validation** *(optional)* | Ripple/loop/thermal estimates, regulator datasheet calcs | Numbers within budget |
| **5** | **PCB layout** | `DreamcastPSU.kicad_pcb` — fit to bay, ground strategy, EMI-aware placement/routing | Fits envelope; passes layout review |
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
