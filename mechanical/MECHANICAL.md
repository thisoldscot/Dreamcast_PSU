# Mechanical — board outline & fixed features (from donor STEP)

**Source:** `mechanical/Dreamcast_PSU_Board.step` (Autodesk-exported BREP solid
`Dreamcast_PSU_Board`, supplied by the user 2026-06-27). All geometry below was extracted
directly from that solid — it **supersedes** the earlier approximate envelope figures and
resolves the §4 `[CAPTURE]` items.

## Datum & coordinate system
- **Origin = board centre.** **+X = length** (USB-C/inlet end at X = −75, output/VH end at
  X = +75). **+Y = width** (Y = −25 … +25). **Top view, Y up** (maths convention).
- Board size **150.0 × 50.0 mm**, thickness **1.6 mm**.
- *KiCad note:* KiCad's PCB Y axis points **down**, so when placing into `Edge.Cuts`
  either flip Y (y_kicad = −y) or set a grid origin at board centre and keep signs.

## Outline (6-edge polygon — has a corner notch)
Vertices in order (close back to the first):

| # | X | Y |
|---|------|------|
| 1 | −75.0 | +25.0 |
| 2 | +75.0 | +25.0 |
| 3 | +75.0 | −25.0 |
| 4 | −62.5 | −25.0 |
| 5 | −62.5 | −15.0 |
| 6 | −75.0 | −15.0 |

→ A 150 × 50 rectangle with a **12.5 mm (X) × 10 mm (Y) rectangular notch removed from
the inlet-end (−X) / −Y corner** (region X ∈ [−75, −62.5], Y ∈ [−25, −15]). The inlet
edge (X = −75) is therefore only **40 mm** long (Y = −15 … +25). Corners are square (no
fillets in the model).

## Holes & fixed connectors

| Feature | Qty | Centre(s) (X, Y) | Ø | Notes |
|---|---|---|---|---|
| **Mounting holes (M3)** | 2 | (−58.0, −20.0), (+60.0, −20.0) | 3.4 mm | M3 clearance; both on the −Y side, 118 mm apart. Bolt to stock bay bosses. |
| **VH 6-pin output** | 6 | X = +67.5; Y = 1, 5, 9, 13, 17, 21 | 2.3 mm | 4.0 mm pitch (JST VH 3.96 mm). **Pin 1 = Y = 1 = +3V3**; pin 6 = Y = 21 = +12 V. Mates stock VHR-6N. |
| **On/off switch connector** | 2 | (−47.5, −21.5), (−47.5, −14.0) | 1.2 mm | 7.5 mm spacing, along −Y edge near the inlet end. Drives the soft-enable (DESIGN §3.2). |

## Generated into the PCB (2026-06-27)
`gen_pcb.py` writes this geometry into `DreamcastPSU.kicad_pcb`: the exact Edge.Cuts
outline (6-segment notched polygon), 2× M3 mounting holes, and **locked connector
anchors** J1 (USB-C, inlet edge), J2 (VH output) and J5 (switch) registered onto the
donor holes — with Dwgs.User markers + `+3V3/+12V` labels for visual checking. Transform:
`KX = x+175, KY = −y+105` (board spans KiCad X 100–250, Y 80–130). Render:
`docs/DreamcastPSU_outline.png`. **VH pin1 = +3V3 orientation verified by render.** DRC has
0 real geometry errors (the clearance/parity items are the expected no-netlist artifacts;
USB-C edge-clearance is normal for an edge receptacle). Regenerate after edits:
`python gen_pcb.py`, then `kicad-cli pcb drc`.

## Fixed-placement consequences for layout (Stage 5)
- **USB-C receptacle** goes on the **inlet edge (X = −75)**, clear of the −Y corner notch.
- **VH header** is fixed at X = +67.5 — reserve clean wide output copper at the +X end.
- **Switch connector** fixed at X = −47.5 (near inlet) — route its 2 pins to the enable logic.
- The two **M3 holes** and their keep-outs are placement anchors; nothing tall under bay ribs.

## Still to confirm (electrical, not geometric)
- **Switch connector:** which of the two pins is which, switch type (assume latching), and
  the mating connector/housing part number.
- **VH / switch housings:** exact JST part numbers for the BOM (geometry already fixed).
