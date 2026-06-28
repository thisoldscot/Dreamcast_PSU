#!/usr/bin/env python
"""Generate the board outline + fixed-feature anchors into DreamcastPSU.kicad_pcb.

From the donor-STEP geometry (mechanical/MECHANICAL.md):
  * Edge.Cuts: the exact notched 150x50 outline.
  * 2x M3 mounting holes at the donor centres.
  * Connector ANCHORS placed + LOCKED at the exact donor positions, referenced to
    match the schematic (J1 USB-C, J2 VH output, J5 on/off switch): so the board is
    pinned to the console's harness/standoffs before Stage-5 layout. Pin1 of the VH
    header (=+3V3) is registered onto donor pin1 (Y=1) — verified by render.
  * Dwgs.User markers at every donor connector hole (with +3V3/+12V labels on the VH
    header) so pad-on-hole registration is visually checkable.

Coordinate transform (STEP centre-origin, Y-up)  ->  (KiCad, Y-down):
    KX = x + 175 ,  KY = -y + 105      (board spans X 100..250, Y 80..130 mm)

Run:  python gen_pcb.py    (KiCad closed). Then re-run DRC via kicad-cli.
"""
import os, math, uuid
from kiutils.board import Board
from kiutils.footprint import Footprint
from kiutils.items.gritems import GrLine, GrCircle, GrText
from kiutils.items.common import Position, Effects

HERE = os.path.dirname(os.path.abspath(__file__))
FPDIR = r"C:/Program Files/KiCad/10.0/share/kicad/footprints"
PRJFP = os.path.join(HERE, "lib", "DreamcastPSU.pretty")
PCB = os.path.join(HERE, "DreamcastPSU.kicad_pcb")

def KX(x): return round(x + 175.0, 4)
def KY(y): return round(-y + 105.0, 4)
def nu():  return str(uuid.uuid4())

# KiCad footprint rotation (Y-down board frame).  Verified by render: angle 90 maps a
# local +X pad row onto KiCad -Y (so VH pin1 lands at the +Y/STEP-Y=1 / +3V3 hole).
def Rk(deg, x, y):
    a = math.radians(deg)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))

bd = Board().from_file(PCB)
bd.graphicItems.clear()
bd.footprints.clear()

# ---- Edge.Cuts outline (6-vertex notched polygon) -------------------------
OUT = [(-75, 25), (75, 25), (75, -25), (-62.5, -25), (-62.5, -15), (-75, -15)]
pts = [(KX(x), KY(y)) for x, y in OUT]
for i in range(len(pts)):
    a, b = pts[i], pts[(i + 1) % len(pts)]
    bd.graphicItems.append(GrLine(start=Position(*a), end=Position(*b),
                                  layer="Edge.Cuts", width=0.1, tstamp=nu()))

# ---- helper: load, position, re-id and lock a footprint -------------------
def anchor(libdir, name, ref, value, x, y, angle, lock=True):
    f = Footprint.from_file(f"{libdir}/{name}.kicad_mod")
    f.position = Position(x, y, angle)
    f.layer = "F.Cu"
    f.locked = lock
    f.tstamp = nu()
    f.properties["Reference"] = ref
    f.properties["Value"] = value
    for p in f.pads:
        try: p.tstamp = nu()
        except Exception: pass
    for g in f.graphicItems:
        if hasattr(g, "tstamp"): g.tstamp = nu()
    bd.footprints.append(f)
    return f

# compute footprint origin so a chosen local point lands on a KiCad target
def place_for(local_pt, target, angle):
    rx, ry = Rk(angle, *local_pt)
    return (round(target[0] - rx, 4), round(target[1] - ry, 4))

# ---- mounting holes (M3) --------------------------------------------------
MH = f"{FPDIR}/MountingHole.pretty"
anchor(MH, "MountingHole_3.2mm_M3", "H1", "M3", KX(-58), KY(-20), 0)
anchor(MH, "MountingHole_3.2mm_M3", "H2", "M3", KX(60),  KY(-20), 0)

# ---- J2: VH 6-pin output (pin1=+3V3 at STEP Y=1) --------------------------
# pads local: 1..6 along +X at 3.96 pitch, midpoint local (9.9,0).
VH_ANGLE = 90
vh_centroid = (KX(67.5), KY(11.0))                 # donor pin centroid
vx, vy = place_for((9.9, 0.0), vh_centroid, VH_ANGLE)
anchor(f"{FPDIR}/Connector_JST.pretty", "JST_VH_B6P-VH_1x06_P3.96mm_Vertical",
       "J2", "VH-OUT", vx, vy, VH_ANGLE)

# ---- J1: USB-C on the inlet edge (mouth faces -X / outward) ---------------
USB_ANGLE = 90
anchor(f"{FPDIR}/Connector_USB.pretty", "USB_C_Receptacle_Amphenol_12401610E4-2A",
       "J1", "USB-C", 106.0, 100.0, USB_ANGLE)

# ---- J5: on/off switch connector (donor 7.5mm pitch) ----------------------
SW_ANGLE = 0
sx, sy = place_for((0.0, 0.0), (KX(-47.5), KY(-14.0)), SW_ANGLE)   # pad1 -> STEP(-47.5,-14)
anchor(PRJFP, "Switch_2P_P7.50mm", "J5", "PWR-SW", sx, sy, SW_ANGLE)

# ---- Dwgs.User verification markers + labels ------------------------------
def marker(x, y, r):
    bd.graphicItems.append(GrCircle(center=Position(x, y), end=Position(x + r, y),
                                    layer="Dwgs.User", width=0.12, tstamp=nu()))
def label(x, y, t, size=1.2):
    bd.graphicItems.append(GrText(text=t, position=Position(x, y, 0),
        layer="Dwgs.User", effects=Effects(), tstamp=nu()))

for yv in (1, 5, 9, 13, 17, 21):                    # VH donor pins
    marker(KX(67.5), KY(yv), 1.15)
label(KX(67.5) - 9, KY(1),  "VH pin1 = +3V3")
label(KX(67.5) - 9, KY(21), "VH pin6 = +12V")
for xy in ((-47.5, -14.0), (-47.5, -21.5)):         # switch donor holes
    marker(KX(*xy[::1]) if False else KX(xy[0]), KY(xy[1]), 0.6)
label(KX(-47.5) - 6, KY(-17.75), "SW (pinout TBD)")
# datum crosshair at board centre (STEP origin)
cx, cy = KX(0), KY(0)
bd.graphicItems.append(GrLine(start=Position(cx-3, cy), end=Position(cx+3, cy), layer="Dwgs.User", width=0.12, tstamp=nu()))
bd.graphicItems.append(GrLine(start=Position(cx, cy-3), end=Position(cx, cy+3), layer="Dwgs.User", width=0.12, tstamp=nu()))
label(cx + 3, cy, "datum (board centre)")

bd.to_file(PCB)
print("wrote", PCB)
print("footprints:", len(bd.footprints), " graphics:", len(bd.graphicItems))
print("J2(VH) origin:", (vx, vy), "angle", VH_ANGLE, "-> pad1 target", (KX(67.5), KY(1)))
