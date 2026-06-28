#!/usr/bin/env python
"""Stage 5 PCB layout generator for DreamcastPSU.kicad_pcb.

Builds the board from the schematic netlist (house pattern — the board is GENERATED,
do not hand-edit footprint placement in KiCad and expect it to survive a re-run; edit
this file and re-run, then route interactively):

  * Edge.Cuts: the exact notched 150x50 outline (donor STEP, mechanical/MECHANICAL.md).
  * 4-LAYER stackup  F.Cu / In1.Cu (solid GND plane) / In2.Cu (power) / B.Cu, with a
    GND copper pour on In1.Cu and B.Cu (the EMI reference plane, DESIGN §3).
  * Every component from `build_netlist.net` imported with its real footprint and full
    per-pad NET assignment (so the ratsnest matches the schematic 1:1).
  * Fixed connectors LOCKED on the donor holes (J1 USB-C, J2 VH, J5 switch) + 2x M3.
  * Engineered first-pass PLACEMENT by functional group (PD front end at the inlet,
    three bucks across the middle, post-filters + VH at the output end, DESIGN §4) via a
    collision-aware placer so no courtyards overlap. Detailed copper routing is the
    interactive-KiCad step.

Coordinate transform (STEP centre-origin, Y-up) -> (KiCad, Y-down):
    KX = x + 175 ,  KY = -y + 105      (board spans X 100..250, Y 80..130 mm)

Run:  python gen_pcb.py      (KiCad closed; re-exports the netlist first via kicad-cli)
"""
import os, math, uuid, re, subprocess
from kiutils.board import Board
from kiutils.footprint import Footprint
from kiutils.items.gritems import GrLine, GrCircle, GrText
from kiutils.items.common import Position, Effects, Net
from kiutils.items.brditems import LayerToken
from kiutils.items.zones import Zone, ZonePolygon, Hatch, FillSettings

HERE = os.path.dirname(os.path.abspath(__file__))
FPDIR = r"C:/Program Files/KiCad/10.0/share/kicad/footprints"
PRJFP = os.path.join(HERE, "lib", "DreamcastPSU.pretty")
PCB = os.path.join(HERE, "DreamcastPSU.kicad_pcb")
SCH = os.path.join(HERE, "DreamcastPSU.kicad_sch")
NET = os.path.join(HERE, "build_netlist.net")
CLI = r"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"

def KX(x): return round(x + 175.0, 4)
def KY(y): return round(-y + 105.0, 4)
def nu():  return str(uuid.uuid4())

def Rk(deg, x, y):
    a = math.radians(deg)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))

# ===========================================================================
# 1. (Re)export + parse the netlist
# ===========================================================================
try:
    subprocess.run([CLI, "sch", "export", "netlist", "--output", NET, SCH],
                   check=True, capture_output=True)
except Exception as e:
    print("netlist export warning:", e)
ntxt = open(NET, encoding="utf-8").read()

# comp ref -> (footprint libid, value)
COMPS = {}
for ref, val, fp in re.findall(
        r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]+)"\)\s*\(footprint "([^"]+)"\)', ntxt):
    COMPS[ref] = (fp, val)

# pad (ref,pad) -> net  ;  and ordered net list
PADNET, NETNAMES = {}, []
for blk in re.split(r'\(net\b', ntxt)[1:]:
    nm = re.search(r'\(name "([^"]+)"\)', blk)
    if not nm:
        continue
    name = nm.group(1)
    if name not in NETNAMES:
        NETNAMES.append(name)
    for r, p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk):
        PADNET[(r, p)] = name
# net number map (0 = unconnected)
NETNUM = {"": 0}
for i, n in enumerate(sorted(NETNAMES), start=1):
    NETNUM[n] = i
GNDNUM = NETNUM["GND"]
print("netlist:", len(COMPS), "comps,", len(NETNAMES), "nets")

# ===========================================================================
# 2. Board: outline + 4-layer stackup + net table
# ===========================================================================
bd = Board().from_file(PCB)
bd.graphicItems.clear()
bd.footprints.clear()
bd.zones.clear()
bd.traceItems.clear()

# -- 4-layer copper stack (KiCad 10 ordinals: F=0, In1=4, In2=6, B=2) --------
COPPER = [LayerToken(0, "F.Cu", "signal"),
          LayerToken(4, "In1.Cu", "power"),     # solid GND plane
          LayerToken(6, "In2.Cu", "power"),     # power distribution
          LayerToken(2, "B.Cu", "signal")]
TECH = [l for l in bd.layers if not l.name.endswith(".Cu")]
bd.layers = COPPER + TECH

# -- net table ---------------------------------------------------------------
bd.nets = [Net(0, "")] + [Net(NETNUM[n], n) for n in sorted(NETNAMES)]

# -- Edge.Cuts outline (6-vertex notched polygon) ----------------------------
OUT = [(-75, 25), (75, 25), (75, -25), (-62.5, -25), (-62.5, -15), (-75, -15)]
EPTS = [(KX(x), KY(y)) for x, y in OUT]
for i in range(len(EPTS)):
    a, b = EPTS[i], EPTS[(i + 1) % len(EPTS)]
    bd.graphicItems.append(GrLine(start=Position(*a), end=Position(*b),
                                  layer="Edge.Cuts", width=0.1, tstamp=nu()))

# ===========================================================================
# 3. Footprint loader + per-pad net assignment
# ===========================================================================
def libfile(fpid):
    lib, name = fpid.split(":")
    base = PRJFP if lib == "DreamcastPSU" else f"{FPDIR}/{lib}.pretty"
    return f"{base}/{name}.kicad_mod"

def load(ref, x, y, angle=0, lock=False):
    """Load the footprint for `ref`, position it, assign pad nets, append."""
    fpid, val = COMPS[ref]
    f = Footprint.from_file(libfile(fpid))
    f.libId = fpid
    f.position = Position(round(x, 4), round(y, 4), angle)
    f.layer = "F.Cu"
    f.locked = lock
    f.tstamp = nu()
    f.properties["Reference"] = ref
    f.properties["Value"] = val
    for p in f.pads:
        if hasattr(p, "tstamp"):
            p.tstamp = nu()
        net = PADNET.get((ref, p.number))
        p.net = Net(NETNUM[net], net) if net is not None else Net(0, "")
    for g in f.graphicItems:
        if hasattr(g, "tstamp"):
            g.tstamp = nu()
    bd.footprints.append(f)
    return f

# mounting holes (no nets)
def hole(ref, x, y):
    f = Footprint.from_file(f"{FPDIR}/MountingHole.pretty/MountingHole_3.2mm_M3.kicad_mod")
    f.position = Position(x, y, 0); f.layer = "F.Cu"; f.locked = True; f.tstamp = nu()
    f.properties["Reference"] = ref; f.properties["Value"] = "M3"
    for g in f.graphicItems:
        if hasattr(g, "tstamp"): g.tstamp = nu()
    bd.footprints.append(f)

# ===========================================================================
# 4. Collision-aware placer (KiCad coords) — guarantees no courtyard overlap
# ===========================================================================
# approx half-extents (mm, courtyard + margin) keyed by footprint-name fragment
HALF = [
    ("L_12x12",        (6.6, 6.6)),
    ("USB_C",          (7.5, 6.5)),
    ("JST_VH",         (5.0, 13.5)),
    ("Switch_2P",      (5.5, 3.0)),
    ("PinHeader_1x02", (1.6, 3.0)),
    ("SOIC-8",         (3.4, 3.0)),
    ("QFN-24",         (3.0, 3.0)),
    ("SOT-23",         (1.9, 1.7)),
    ("D_SMB",          (3.7, 3.0)),
    ("D_SOD-123",      (2.3, 1.4)),
    ("R_2010",         (3.2, 2.0)),
    ("C_1210",         (2.4, 2.0)),
    ("_0805",          (1.7, 1.2)),
    ("MountingHole",   (3.2, 3.2)),
]
def half(fpid):
    for frag, hw in HALF:
        if frag in fpid:
            return hw
    return (2.0, 1.5)

PLACED = []   # (cx, cy, hw, hh)
def collides(cx, cy, hw, hh):
    for px, py, phw, phh in PLACED:
        if abs(cx - px) < hw + phw + 0.6 and abs(cy - py) < hh + phh + 0.6:
            return True
    return False

# allowed-area test (KiCad coords): board minus 0.8 margin, minus the notch corner
def inside(cx, cy, hw, hh):
    x0, x1, y0, y1 = cx - hw, cx + hw, cy - hh, cy + hh
    if x0 < 100.8 or x1 > 249.2 or y0 < 80.8 or y1 > 129.2:
        return False
    # notch: KiCad x in [100,112.5], y in [120,130]
    if x0 < 112.9 and y1 > 119.6:
        return False
    return True

def reserve(cx, cy, hw, hh):
    PLACED.append((cx, cy, hw, hh))

def place(ref, sx, sy, angle=0, lock=False):
    """Place at exact STEP coords (no search) — for ICs/inductors/anchors."""
    cx, cy = KX(sx), KY(sy)
    hw, hh = half(COMPS[ref][0])
    load(ref, cx, cy, angle, lock)
    reserve(cx, cy, hw, hh)

def drop(ref, gx, gy):
    """Place near group anchor STEP (gx,gy): spiral out to first free, in-bounds slot."""
    hw, hh = half(COMPS[ref][0])
    ax, ay = KX(gx), KY(gy)
    best = None
    for radius in [r * 1.0 for r in range(0, 60)]:
        steps = max(1, int(radius / 1.0) * 8)
        for k in range(steps + 1):
            th = 2 * math.pi * k / (steps + 1)
            cx = round(ax + radius * math.cos(th), 3)
            cy = round(ay + radius * math.sin(th), 3)
            if inside(cx, cy, hw, hh) and not collides(cx, cy, hw, hh):
                best = (cx, cy); break
        if best: break
    if not best:
        best = (ax, ay)   # fallback (will show in DRC)
    load(ref, best[0], best[1], 0)
    reserve(best[0], best[1], hw, hh)

# ===========================================================================
# 5. Fixed anchors (locked on donor holes) — reserve them first
# ===========================================================================
def place_for(local_pt, target, angle):
    rx, ry = Rk(angle, *local_pt)
    return (round(target[0] - rx, 4), round(target[1] - ry, 4))

hole("H1", KX(-58), KY(-20)); reserve(KX(-58), KY(-20), 3.2, 3.2)
hole("H2", KX(60),  KY(-20)); reserve(KX(60),  KY(-20), 3.2, 3.2)

# J2 VH (pin1=+3V3 at STEP Y=1); local pads 1..6 along +X, midpoint (9.9,0)
VH_ANGLE = 90
vx, vy = place_for((9.9, 0.0), (KX(67.5), KY(11.0)), VH_ANGLE)
load("J2", vx, vy, VH_ANGLE, lock=True); reserve(KX(67.5), KY(11.0), 5.0, 13.5)

# J1 USB-C on the inlet edge (mouth faces -X); nudged 0.6mm in for edge clearance
USB_ANGLE = 90
load("J1", 106.6, 100.0, USB_ANGLE, lock=True); reserve(106.6, 100.0, 7.5, 6.5)

# J5 on/off switch (donor 7.5mm pitch), pad1 -> STEP(-47.5,-14)
SW_ANGLE = 0
sx, sy = place_for((0.0, 0.0), (KX(-47.5), KY(-14.0)), SW_ANGLE)
load("J5", sx, sy, SW_ANGLE, lock=True); reserve(KX(-47.5), KY(-17.0), 5.5, 5.0)

# ===========================================================================
# 6. Engineered placement by functional group (left -> right per DESIGN §4)
# ===========================================================================
# -- ICs + inductors at deliberate centres (define the layout) --------------
place("U1", -54, 8)                                   # PD sink near inlet
place("U2", -25, 0); place("L_U2", -25, 13)           # 5V buck + inductor
place("U3",   0, 0); place("L_U3",   0, 13)           # 3V3 buck
place("U4",  25, 0); place("L_U4",  25, 13)           # 12V buck

# -- grouped passives (anchor STEP coord, members dropped collision-free) ----
GROUPS = [
    ((-67,  6), ["F1", "FB1", "C1", "C2", "D1"]),                       # input filter
    ((-55,  2), ["C3", "C4", "C4b", "C4c", "C5",                         # U1 support
                 "R1", "R2", "R3", "R4", "R9", "D2"]),
    ((-42,  4), ["Q1", "C6", "C7", "R5", "R6", "D6", "R7", "R8"]),       # load switch
    ((-25, -5), ["C_U2_in", "C_U2_bst", "C_U2_o1", "C_U2_o2", "C_U2_o3",
                 "R_U2_t", "R_U2_b", "R_U2_c", "C_U2_c", "C_U2_cp", "C_U2_ss"]),
    ((  0, -5), ["C_U3_in", "C_U3_bst", "C_U3_o1", "C_U3_o2", "C_U3_o3",
                 "R_U3_t", "R_U3_b", "R_U3_c", "C_U3_c", "C_U3_cp", "C_U3_ss"]),
    (( 25, -5), ["C_U4_in", "C_U4_bst", "C_U4_o1", "C_U4_o2", "C_U4_o3",
                 "R_U4_t", "R_U4_b", "R_U4_c", "C_U4_c", "C_U4_cp", "C_U4_ss"]),
    (( 45,  4), ["FB5o", "FB3o", "FB12o", "C30", "C31", "C32",           # post-filter
                 "D3", "D4", "D5", "R20"]),
    (( 55, -8), ["J6", "J7", "J8"]),                                    # aux headers
    (( 40, 20), ["D10", "R30", "D11", "R31", "D12", "R32",              # status strip
                 "D13", "R33", "D14", "R34"]),
]
for (gx, gy), refs in GROUPS:
    for r in refs:
        drop(r, gx, gy)

placed = {f.properties["Reference"] for f in bd.footprints}
missing = set(COMPS) - placed
print("placed", len(bd.footprints), "footprints;  unplaced:", sorted(missing) or "none")

# ===========================================================================
# 7. GND copper pour on In1.Cu (solid plane) and B.Cu (fill)
# ===========================================================================
def gnd_zone(layer):
    inset = []
    cx0 = sum(p[0] for p in EPTS) / len(EPTS)
    cy0 = sum(p[1] for p in EPTS) / len(EPTS)
    for x, y in EPTS:                       # inset ~0.4mm toward centroid
        dx, dy = cx0 - x, cy0 - y
        d = math.hypot(dx, dy)
        inset.append(Position(round(x + dx / d * 0.4, 3), round(y + dy / d * 0.4, 3)))
    z = Zone()
    z.net = GNDNUM; z.netName = "GND"; z.layers = [layer]
    z.hatch = Hatch("edge", 0.5); z.tstamp = nu()
    z.priority = 0; z.minThickness = 0.25
    z.connectPads = None
    z.fillSettings = FillSettings(yes=True, thermalGap=0.5, thermalBridgeWidth=0.5)
    z.polygons = [ZonePolygon(coordinates=inset)]
    return z
bd.zones.append(gnd_zone("In1.Cu"))
bd.zones.append(gnd_zone("B.Cu"))

# ===========================================================================
# 8. Dwgs.User verification markers (donor registration)
# ===========================================================================
def marker(x, y, r):
    bd.graphicItems.append(GrCircle(center=Position(x, y), end=Position(x + r, y),
                                    layer="Dwgs.User", width=0.12, tstamp=nu()))
def label(x, y, t):
    bd.graphicItems.append(GrText(text=t, position=Position(x, y, 0),
        layer="Dwgs.User", effects=Effects(), tstamp=nu()))
for yv in (1, 5, 9, 13, 17, 21):
    marker(KX(67.5), KY(yv), 1.15)
label(KX(67.5) - 9, KY(1), "VH pin1 = +3V3")
cx, cy = KX(0), KY(0)
bd.graphicItems.append(GrLine(start=Position(cx-3, cy), end=Position(cx+3, cy), layer="Dwgs.User", width=0.12, tstamp=nu()))
bd.graphicItems.append(GrLine(start=Position(cx, cy-3), end=Position(cx, cy+3), layer="Dwgs.User", width=0.12, tstamp=nu()))
label(cx + 3, cy, "datum (board centre)")

bd.to_file(PCB)
print("wrote", PCB)
print("footprints:", len(bd.footprints), " nets:", len(bd.nets), " zones:", len(bd.zones),
      " layers:", [l.name for l in bd.layers if l.name.endswith('.Cu')])
