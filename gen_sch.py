#!/usr/bin/env python
"""Generate DreamcastPSU.kicad_sch (KiCad 10) — USB-C PD -> 3.3/5/12 V PSU.

Label-driven netlist (same toolchain/conventions as the Timegrapher generators):
  * every used pin endpoint gets a global label or a GND power port; nets connect
    by label name, so there are (almost) no drawn wires to get wrong.
  * custom parts (AP64501 buck, CYPD3177 PD sink) live in lib/DreamcastPSU.kicad_sym;
    everything else is stock KiCad 10 symbols.
  * references are FIXED here and mirror SCHEMATIC.md 1:1 — do NOT re-annotate in
    KiCad; edit this generator and re-run.

Architecture (see SCHEMATIC.md / DESIGN.md):
  USB-C(J1) -> input filter -> CYPD3177(U1) negotiates highest PDO, drives FET_EN
  -> P-FET load switch(Q1) driven directly by FET_EN (slew-rate soft-start),
     gated by the console latching switch(J5) in series with the gate-drive line
  -> VIN_SW -> three AP64501 bucks (U2 5V, U3 3V3, U4 12V) -> ferrite post-filters
  -> VH header(J2). 12V has preload(R) + OVP TVS for the unloaded GDEMU case.

Run with the default Python (kiutils):  python gen_sch.py
"""
import os, uuid
from kiutils.schematic import Schematic
from kiutils.items.schitems import (SchematicSymbol, GlobalLabel, Position,
    SymbolProjectInstance, SymbolProjectPath, HierarchicalSheetInstance, NoConnect)
from kiutils.items.common import Property, Effects
from kiutils.symbol import SymbolLib

HERE = os.path.dirname(os.path.abspath(__file__))
SYMDIR = r"C:/Program Files/KiCad/10.0/share/kicad/symbols"
LIBDIR = os.path.join(HERE, "lib")
PROJ = "DreamcastPSU"
OUT = os.path.join(HERE, "DreamcastPSU.kicad_sch")

sch = Schematic().create_new()
sch.version = "20230121"
sch.uuid = "09df9a62-abfd-4834-9d41-c7d7d65b75bd"   # keep root-sheet UUID stable
ROOT = "/" + sch.uuid                                # symbol instance path = root sheet UUID
sch.paper.paperSize = "A2"

GRID = 1.27
def snap(v):
    return round(v / GRID) * GRID

POWER_SYM = {"GND"}                      # drawn as power ports

LOCAL_LIBS = {"DreamcastPSU"}
def _libfile(lib):
    base = LIBDIR if lib in LOCAL_LIBS else SYMDIR
    return base + "/" + lib + ".kicad_sym"

_libcache = {}
def get_pins(lib, name):
    key = lib + ":" + name
    if key not in _libcache:
        sl = SymbolLib.from_file(_libfile(lib))
        s = next(x for x in sl.symbols if x.entryName == name)
        s.libId = key; s.libraryNickname = lib; s.entryName = name
        if not any(getattr(x, "libId", None) == key for x in sch.libSymbols):
            sch.libSymbols.append(s)
        _libcache[key] = {p.number: (p.position.X, p.position.Y)
                          for u in s.units for p in u.pins}
    return _libcache[key]

_pwr_n = 0
def _add_symbol(lib, name, ref, value, fp, x, y, angle=0, in_bom=True):
    get_pins(lib, name)
    sym = SchematicSymbol()
    sym.libraryNickname = lib; sym.entryName = name; sym.libId = lib + ":" + name
    sym.position = Position(snap(x), snap(y), angle); sym.unit = 1
    sym.uuid = str(uuid.uuid4())
    sym.inBom = in_bom; sym.onBoard = True
    fp_prop = Property(key="Footprint", value=fp, id=2, position=Position(snap(x), snap(y), 0))
    fp_prop.effects = Effects(hide=True)
    sym.properties = [
        Property(key="Reference", value=ref, id=0, position=Position(snap(x) + 2.54, snap(y) - 7.62, 0)),
        Property(key="Value", value=value, id=1, position=Position(snap(x) + 2.54, snap(y) + 7.62, 0)),
        fp_prop,
    ]
    sym.instances = [SymbolProjectInstance(name=PROJ,
        paths=[SymbolProjectPath(sheetInstancePath=ROOT, reference=ref, unit=1)])]
    sch.schematicSymbols.append(sym)
    return sym

def _outward(px, py):
    if abs(px) >= abs(py):
        dx = -1 if px < 0 else 1
        return (180 if dx < 0 else 0)
    return (90 if (-1 if py > 0 else 1) < 0 else 270)

def _net_tag(net, x, y, ang):
    global _pwr_n
    if net in POWER_SYM:
        _pwr_n += 1
        _add_symbol("power", net, "#PWR%02d" % _pwr_n, net, "", x, y, angle=ang, in_bom=False)
    else:
        gl = GlobalLabel(text=net, position=Position(snap(x), snap(y), ang))
        gl.uuid = str(uuid.uuid4())
        sch.globalLabels.append(gl)

def place(lib, name, ref, value, fp, x, y, netmap, nc_rest=False, angle=0):
    _add_symbol(lib, name, ref, value, fp, x, y, angle)
    for num, (px, py) in get_pins(lib, name).items():
        sx, sy = snap(x + px), snap(y - py)
        if num in netmap:
            _net_tag(netmap[num], sx, sy, _outward(px, py))
        elif nc_rest:
            n = NoConnect(position=Position(sx, sy)); n.uuid = str(uuid.uuid4())
            sch.noConnects.append(n)

_flg = 0
def pwr_flag(net, x, y):
    global _flg
    _flg += 1
    _add_symbol("power", "PWR_FLAG", "#FLG%02d" % _flg, "PWR_FLAG", "", x, y, in_bom=False)
    _net_tag(net, x, y, 90)

# ---- grid cell allocator (generous spacing so no pins ever coincide) -------
_col = _row = 0
def cell():
    global _col, _row
    x = 50 + _col * 60
    y = 50 + _row * 70
    _col += 1
    if _col >= 7:
        _col = 0; _row += 1
    return x, y

FP = dict(
    r="Resistor_SMD:R_0805_2012Metric",
    c="Capacitor_SMD:C_0805_2012Metric",
    cb="Capacitor_SMD:C_1210_3225Metric",
    led="LED_SMD:LED_0805_2012Metric",
    smb="Diode_SMD:D_SMB",
    sod="Diode_SMD:D_SOD-123",
    sot="Package_TO_SOT_SMD:SOT-23",
    fb="Inductor_SMD:L_0805_2012Metric",
    ind="Inductor_SMD:L_12x12mm_H8mm",
    pf="Resistor_SMD:R_2010_5025Metric",
    hdr2="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    usb="Connector_USB:USB_C_Receptacle_Amphenol_12401610E4-2A",
    vh="Connector_JST:JST_VH_B6P-VH_1x06_P3.96mm_Vertical",
    qfn="Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm_ThermalVias",     # CYPD3177
    so8ep="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm_ThermalVias",    # AP64501
)
def R(ref, val, a, b):
    x, y = cell(); place("Device", "R", ref, val, FP["r"], x, y, {"1": a, "2": b})
def C(ref, val, a, b, big=False):
    x, y = cell(); place("Device", "C", ref, val, FP["cb" if big else "c"], x, y, {"1": a, "2": b})

# ===========================================================================
# USB-C input + PD sink + input filter
# ===========================================================================
x, y = cell()
place("Connector", "USB_C_Receptacle_PowerOnly_24P", "J1", "USB-C", FP["usb"], x, y, {
    "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND",
    "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
    "A5": "CC1", "B5": "CC2", "SH": "GND"})

place("Device", "Polyfuse", "F1", "MF-R400", FP["pf"], *cell(), {"1": "VBUS", "2": "VBUS_F"})
place("Device", "FerriteBead", "FB1", "CMC/600R", FP["fb"], *cell(), {"1": "VBUS_F", "2": "VBUS_FILT"})
C("C1", "47uF/35V", "VBUS_FILT", "GND", big=True)
C("C2", "10uF/35V", "VBUS_FILT", "GND", big=True)
place("Device", "D_TVS", "D1", "SMBJ22A", FP["smb"], *cell(), {"1": "VBUS_FILT", "2": "GND"})

# Pinout per Infineon DS 002-25383 Rev.*C (verified against datasheet 2026-06-28).
# VBUS_IN(18) is the chip's HV supply + voltage monitor -> tied straight to VBUS_FILT.
# VDC_OUT(11) monitors the switched output -> VIN_SW (output of the load switch Q1).
# VBUS_FET_EN(3) -> FET_EN enable logic. Unused pins (SAFE_PWR_EN/HPI/GPIO/FLIP/D+/D-/
# DNU) are no-connect. VBUS_MAX(2)->VDDD (>=5/6 = 20 V) and ISNK_FINE(6)->GND (+0 A).
x, y = cell()
place("DreamcastPSU", "CYPD3177", "U1", "CYPD3177", FP["qfn"], x, y, {
    "1": "VMIN", "2": "VDDD", "3": "FET_EN", "5": "ICRS", "6": "GND",
    "9": "FAULT", "11": "VIN_SW", "14": "CC2", "15": "CC1",
    "18": "VBUS_FILT", "19": "GND", "22": "GND", "23": "VDDD",
    "24": "VCCD", "25": "GND"},
    nc_rest=True)
C("C3", "1uF", "VBUS_FILT", "GND")              # local VBUS_IN decoupling
C("C4", "1uF", "VDDD", "GND")                   # VDDD = internal 3V3 reg: 1uF + 2x100nF (DS p.8)
C("C4b", "100nF", "VDDD", "GND")
C("C4c", "100nF", "VDDD", "GND")
C("C5", "1uF", "VCCD", "GND")                   # VCCD = internal 1V8 reg
# Voltage window request (Table 2): VBUS_MIN = 15 V (3/6 -> 5.1k/5.1k)
R("R1", "5.1k", "VDDD", "VMIN")
R("R2", "5.1k", "VMIN", "GND")
# Current request (Table 3): ISNK_COARSE = 2 A (2/6 -> 5.1k/2.4k); ISNK_FINE = +0 (GND)
R("R3", "5.1k", "VDDD", "ICRS")
R("R4", "2.4k", "ICRS", "GND")
# FAULT is driven active-HIGH on fault (DS 4.1) -> LED to GND lights on fault
R("R9", "470", "FAULT", "FLED")
place("Device", "LED", "D2", "FAULT", FP["led"], *cell(), {"2": "FLED", "1": "GND"})

# ===========================================================================
# Load switch: VBUS_FILT --Q1(P)--> VIN_SW.  Per DS 002-25383 (Rev.*C) the
# VBUS_FET_EN pin is a SLEW-RATE-CONTROLLED PMOS gate driver, driven 0<->VBUS,
# meant to drive the PFET gate directly through a series resistor (the DS ref.
# circuit ties a ~50k Rgs gate->source).  We drive Q1 directly and gate it with
# the console latching switch J5 IN SERIES with the gate-drive line:
#   switch OPEN  -> gate held at source by Rgs  -> Q1 OFF (system off)
#   switch CLOSED-> VBUS_FET_EN drives the gate -> Q1 ON only on a valid contract
# This preserves the IC's slew-rate soft-start and removes the old 2N7002 hack
# (whose gate saw the full 20V VBUS, at the 2N7002 +/-20V Vgs abs-max).
# D6 clamps Q1 Vgs to ~15V so it stays inside the PFET +/-20V Vgs limit at 20V.
# ===========================================================================
place("Device", "Q_PMOS", "Q1", "DMP4015SFG", FP["sot"], *cell(),
      {"S": "VBUS_FILT", "G": "GATE1", "D": "VIN_SW"})   # 40V P-ch (Vds margin over TVS clamp)
R("R5", "51k", "GATE1", "VBUS_FILT")            # Rgs - default OFF (DS ref. uses ~50k)
place("Device", "D_Zener", "D6", "BZT52C15", FP["sod"], *cell(),
      {"1": "VBUS_FILT", "2": "GATE1"})         # 15V Vgs clamp: K=source, A=gate
R("R6", "10k", "GATE1", "GATE_DRV")             # Rg series gate resistor
place("Connector_Generic", "Conn_01x02", "J5", "PWR-SW",
      "DreamcastPSU:Switch_2P_P7.50mm", *cell(),
      {"1": "FET_EN", "2": "GATE_DRV"})         # latching SPST in series w/ gate drive
C("C6", "100uF/35V", "VIN_SW", "GND", big=True) # bulk after the switch
C("C7", "10uF/35V", "VIN_SW", "GND", big=True)

# common buck enable divider (enable when VIN_SW present, keep EN in range)
R("R7", "100k", "VIN_SW", "EN_BK")
R("R8", "20k", "EN_BK", "GND")

# ===========================================================================
# Three AP64501 bucks
# ===========================================================================
# Component values per Diodes DS41980 Rev.5 Table 1 (recommended sets for the
# exact output voltages), R2(bottom)=22.1k base; FB ratio Vout=0.8*(1+rtop/rbot).
# COMP = series rc+cc (DS R5/C5) with parallel cp (DS C6); SS via DS Eq.7 Css=5.3*tss.
def buck(uref, val, vout, lx, bst, fb, cmp, ss, rtop, rbot, lval, rc, cc, cp, css):
    place("DreamcastPSU", "AP64501", uref, "AP64501", FP["so8ep"], *cell(), {
        "1": bst, "2": "VIN_SW", "3": "EN_BK", "4": ss, "5": fb, "6": cmp,
        "7": "GND", "8": lx, "9": "GND"})
    C("C_%s_in" % uref, "10uF/35V", "VIN_SW", "GND", big=True)
    C("C_%s_bst" % uref, "0.1uF", bst, lx)
    place("Device", "L", "L_%s" % uref, lval, FP["ind"], *cell(), {"1": lx, "2": vout})
    C("C_%s_o1" % uref, "22uF/25V", vout, "GND", big=True)   # 3x22uF output (DS Table 1 C2)
    C("C_%s_o2" % uref, "22uF/25V", vout, "GND", big=True)
    C("C_%s_o3" % uref, "22uF/25V", vout, "GND", big=True)
    R("R_%s_t" % uref, rtop, vout, fb)
    R("R_%s_b" % uref, rbot, fb, "GND")
    R("R_%s_c" % uref, rc, cmp, "%s_cz" % uref)              # COMP series R (DS R5)
    C("C_%s_c" % uref, cc, "%s_cz" % uref, "GND")            # COMP series C (DS C5)
    C("C_%s_cp" % uref, cp, cmp, "GND")                      # COMP parallel C (DS C6)
    C("C_%s_ss" % uref, css, ss, "GND")                      # soft-start cap (DS Eq.7)

# 5V0 @ 5A : 115k/22.1k -> 4.96V ; L=3.3uH (shared w/ 3V3), COMP 15.8k/2.7nF/33pF, tss~4ms
buck("U2", "5V0", "+5V0", "LX5", "BST5", "FB5", "CMP5", "SS5",
     "115k", "22.1k", "3.3uH", "15.8k", "2.7nF", "33pF", "22nF")
# 3V3 @ 5A : 69.8k/22.1k -> 3.33V ; 20V->3.3V t_on=289ns >> 100ns min (VALIDATED, window OK)
buck("U3", "3V3", "+3V3", "LX3", "BST3", "FB3", "CMP3", "SS3",
     "69.8k", "22.1k", "3.3uH", "10.5k", "2.7nF", "56pF", "22nF")
# 12V0 @ 2A : 309k/22.1k -> 11.99V ; L=10uH ; slow SS 47nF (~9ms) for GDEMU no-load ramp
buck("U4", "12V", "+12V0", "LX12", "BST12", "FB12", "CMP12", "SS12",
     "309k", "22.1k", "10uH", "37.4k", "2.7nF", "15pF", "47nF")

# ---- 12V no-load (GDEMU) mitigation: preload + OVP clamp -------------------
R("R20", "470/0.5W", "+12V0", "GND")                 # permanent min-load
place("Device", "D_TVS", "D3", "SMBJ13A", FP["smb"], *cell(), {"1": "+12V0", "2": "GND"})
# ---- output OVP clamps on 5V/3.3V -----------------------------------------
place("Device", "D_TVS", "D4", "SMBJ5.0A", FP["smb"], *cell(), {"1": "+5V0", "2": "GND"})
place("Device", "D_TVS", "D5", "SMBJ3.3A", FP["smb"], *cell(), {"1": "+3V3", "2": "GND"})

# ===========================================================================
# Per-rail ferrite/LC post-filter -> *_O rails
# ===========================================================================
def postfilter(tag, vin, vout, fbref, cref):
    place("Device", "FerriteBead", fbref, "600R/6A", FP["fb"], *cell(), {"1": vin, "2": vout})
    C(cref, "22uF/25V", vout, "GND", big=True)
postfilter("5V0", "+5V0", "+5V0_O", "FB5o", "C30")
postfilter("3V3", "+3V3", "+3V3_O", "FB3o", "C31")
postfilter("12V", "+12V0", "+12V0_O", "FB12o", "C32")

# ===========================================================================
# VH output header (mates stock VHR-6N), aux headers, status LEDs
# ===========================================================================
place("Connector_Generic", "Conn_01x06", "J2", "VH-OUT", FP["vh"], *cell(), {
    "1": "+3V3_O", "2": "+5V0_O", "3": "GND", "4": "GND", "5": "GND", "6": "+12V0_O"})
place("Connector_Generic", "Conn_01x02", "J6", "AUX-12V", FP["hdr2"], *cell(), {"1": "+12V0_O", "2": "GND"})
place("Connector_Generic", "Conn_01x02", "J7", "AUX-5V",  FP["hdr2"], *cell(), {"1": "+5V0_O", "2": "GND"})
place("Connector_Generic", "Conn_01x02", "J8", "AUX-3V3", FP["hdr2"], *cell(), {"1": "+3V3_O", "2": "GND"})

def statled(dref, rref, rail, node):
    R(rref, "2k2", rail, node)
    place("Device", "LED", dref, "OK", FP["led"], *cell(), {"2": node, "1": "GND"})
statled("D10", "R30", "VBUS_FILT", "L_VIN")     # VIN present
statled("D11", "R31", "VIN_SW",    "L_ON")      # ON (post-switch)
statled("D12", "R32", "+5V0_O",    "L_5V")
statled("D13", "R33", "+3V3_O",    "L_3V3")
statled("D14", "R34", "+12V0_O",   "L_12V")

# ===========================================================================
# PWR_FLAGs so ERC sees every fed rail as driven
# ===========================================================================
# VDDD/VCCD are driven by U1 (power_out), so they get no flag.
for i, net in enumerate(["VBUS", "VBUS_FILT", "VIN_SW",
                         "+3V3", "+5V0", "+12V0", "+3V3_O", "+5V0_O", "+12V0_O", "GND"]):
    pwr_flag(net, 25, 40 + i * 14)

if not sch.sheetInstances:
    sch.sheetInstances.append(HierarchicalSheetInstance(instancePath="/", page="1"))

sch.to_file(OUT)
print("wrote", OUT)
print("symbols:", len(sch.schematicSymbols), "labels:", len(sch.globalLabels),
      "no-connects:", len(sch.noConnects))
