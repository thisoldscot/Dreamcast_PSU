# Dreamcast USB-C PD Power Supply — DESIGN

A plug-and-play internal replacement for the Sega Dreamcast's mains PSU. It takes a
single **USB-C Power Delivery** input, negotiates a high-voltage profile from any
compliant charger/power bank, and generates the three rails the Dreamcast mainboard
expects — quietly, efficiently, and with no soldering to the console.

The board is designed to drop into the original PSU bay and mate with the stock
mainboard power connector, so the only user-visible change is "barrel of mains in"
becomes "USB-C cable in".

> **Status: design brief / requirements.** Voltages, currents, the connector pinout,
> and the mechanical envelope below are the *starting assumptions* and must be
> confirmed against a physical console / community references before schematic capture
> (see Stage 1). Anything marked **[CONFIRM]** is an open question for the user.

---

## 1. Target system — what the Dreamcast needs

The stock Dreamcast PSU delivers three rails plus ground to the mainboard:

| Rail | Nominal | Primary load | Assumed budget **[CONFIRM]** |
|------|---------|--------------|------------------------------|
| **+3.3 V** | 3.3 V | SH-4 CPU / PowerVR2 GPU core | ~2.0 A (peak on heavy scenes) |
| **+5 V** | 5.0 V | Logic, controller ports, GD-ROM/GDEMU logic, VGA/AV | ~2.0 A |
| **+12 V** | 12 V | GD-ROM spindle + sled motor (idle if using GDEMU/MODE) | ~1.0 A peak, ~0 with ODE |
| **GND** | 0 V | return | — |

Total continuous draw is typically well under ~20 W, with brief peaks at GD-ROM
spin-up. A 12 V or higher PD contract at 30–65 W gives generous headroom.

**Open hardware questions for Stage 1 [CONFIRM]:**
- Exact mainboard power connector part / pinout and pin current rating.
- Whether the build targets an **optical GD-ROM** (needs real 12 V @ ~1 A) or an
  **ODE (GDEMU/MODE/USB-GDROM)** install (12 V rail near-idle → smaller/cheaper).
- Region/variant differences (VA0/VA1) in the PSU connector or bay.
- PSU bay internal dimensions, mounting boss locations, and max component height.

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

**Front end — USB-C PD sink.** A standalone PD sink/negotiator (e.g. Infineon
**CYPD3177** "EZ-PD BCR", or an HUSB238 / CH224-class sink) requests a fixed
high-voltage profile (**12 V preferred** [CONFIRM] — lets the 12 V rail be a filtered
pass-through and keeps both buck conversion ratios sane). Includes the CC pull-downs,
Rd, and VBUS discharge the spec requires. Negotiation falls back gracefully to 5 V if
the source can't supply the requested profile (board should refuse to enable the rails
rather than brown-out — see protection).

**Conversion topology (assuming a 12 V contract):**
- **12 V rail:** filtered pass-through of VBUS (ferrite/pi filter + bulk cap + protection).
  If the install is ODE-only, this rail can be downsized.
- **5 V rail:** synchronous buck from 12 V.
- **3.3 V rail:** synchronous buck from 12 V (or cascaded from 5 V to ease the ratio).
  The CPU/GPU rail is the noise-sensitive one — see §3.

Use **modern synchronous buck regulators** (low R_DS(on) integrated FETs) for
efficiency and low ripple — e.g. TI TPS563xx / MPS MP2315-class parts. Avoid the
classic asynchronous MP1584/LM2596 modules: they are noisier and less efficient.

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
- **Optional LDO post-regulator on 3.3 V** (e.g. low-noise LDO from a slightly higher
  pre-reg) for the CPU/GPU rail if bench measurement shows buck ripple is a problem —
  trade a little efficiency for a clean rail. Decide empirically at bring-up (Stage 8).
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

## 4. Mechanical / plug-and-play

- Board outline + mounting holes to match the original PSU bay **[CONFIRM dimensions]**.
- Mates with the **stock mainboard power connector** — no cutting, no soldering to the
  Dreamcast. The original mains PSU is removed and this board takes its place.
- USB-C receptacle positioned to reach the console's rear/side opening (or a short
  pigtail to a panel-mount C jack) — **[CONFIRM] mechanical routing of the USB-C port.**
- Silkscreen rail labels, polarity, and a clear "USB-C PD — 12 V capable source
  required" marking.

---

## 5. Project stages (roadmap)

Each stage has a clear exit criterion before moving on.

| # | Stage | Key outputs | Exit criterion |
|---|-------|-------------|----------------|
| **1** | **Requirements & research** | Confirmed rail budget, connector pinout, PSU-bay envelope, PD profile target, ODE-vs-optical decision | All **[CONFIRM]** items resolved; spec frozen in this doc |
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
