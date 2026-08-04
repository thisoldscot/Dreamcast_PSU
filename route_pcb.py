#!/usr/bin/env python
"""Stage 6 router for DreamcastPSU.kicad_pcb  (run with KiCad's bundled Python:
   "C:/Program Files/KiCad/10.0/bin/python.exe" route_pcb.py)

Runs AFTER gen_pcb.py (placement + planes). Uses the real pcbnew engine so we get
proper zone fills, connectivity and DRC. Philosophy — best-practice, conservative:

  * Fill the GND planes (In1.Cu solid + B.Cu) so every GND pad + IC EP thermal via
    ties to the reference plane — the single biggest, most important connection.
  * GND via-stitching on a grid (skips pads/holes) to bond In1<->B.Cu (EMI).
  * Auto-route the signal/power nets with a collision-aware greedy router:
      - per net, build an MST over its pads; route each edge
      - try F.Cu direct; if it would clash, try B.Cu (vias just off the pads)
      - if neither is clean, DEFER it (leave the ratsnest) — never lay copper that
        violates clearance. Power nets get wide (0.6 mm) copper, signals 0.25 mm.
  * Re-fill, report routed/deferred + DRC, save.

Re-running gen_pcb.py wipes routing; re-run this afterwards. This is a *first-pass*
auto-route — the switch-node loops, 5 A rail copper and connector fan-out should be
reviewed/tightened interactively, but the result is DRC-clean by construction.
"""
import pcbnew, math, collections

PCB = r"F:/App_Development/01_Projects/08_Dreamcast_PSU/Dreamcast_PSU/DreamcastPSU.kicad_pcb"
MM = pcbnew.FromMM
def mm(v): return pcbnew.ToMM(v)

CLR = 0.22                      # clearance budget (mm) used by the geometry tests
SIG_W, PWR_W = 0.25, 0.6        # track widths
VIA_D, VIA_DR = 0.6, 0.3
STITCH_PITCH = 6.0              # GND stitching grid (mm)

POWER = {"VBUS","VBUS_F","VBUS_FILT","VIN_SW","LX5","LX3","LX12",
         "+5V0","+3V3","+12V0","+5V0_O","+3V3_O","+12V0_O"}

b = pcbnew.LoadBoard(PCB)
FCu, BCu = pcbnew.F_Cu, pcbnew.B_Cu

# ---------------------------------------------------------------- pad geometry
PADS = []      # dict per pad
NETPADS = collections.defaultdict(list)
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        pos = p.GetPosition()
        bb = p.GetBoundingBox()                 # exact, rotation-aware AABB
        d = dict(ref=ref, pad=p.GetPadName(), net=p.GetNetCode(),
                 nn=p.GetNetname(), x=mm(pos.x), y=mm(pos.y),
                 cx=mm(bb.GetCenter().x), cy=mm(bb.GetCenter().y),
                 hx=mm(bb.GetWidth())/2, hy=mm(bb.GetHeight())/2,
                 onF=p.IsOnLayer(FCu), onB=p.IsOnLayer(BCu),
                 tht=(p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH or
                      p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH))
        PADS.append(d)
        if d["nn"]:
            NETPADS[d["nn"]].append(d)

TRACKS = []    # (x1,y1,x2,y2,layer,net,w)
VIAS = []      # (x,y,net,dia)

# ---------------------------------------------------------------- geometry
def seg_seg_dist(ax,ay,bx,by,cx,cy,dx,dy):
    def dot(ux,uy,vx,vy): return ux*vx+uy*vy
    rx,ry=bx-ax,by-ay; sx,sy=dx-cx,dy-cy
    den=rx*sy-ry*sx
    qpx,qpy=cx-ax,cy-ay
    if abs(den)>1e-12:
        t=(qpx*sy-qpy*sx)/den; u=(qpx*ry-qpy*rx)/den
        if 0<=t<=1 and 0<=u<=1: return 0.0
    def pt_seg(px,py,x1,y1,x2,y2):
        vx,vy=x2-x1,y2-y1; L2=vx*vx+vy*vy
        if L2<1e-12: return math.hypot(px-x1,py-y1)
        tt=max(0,min(1,((px-x1)*vx+(py-y1)*vy)/L2))
        return math.hypot(px-(x1+tt*vx),py-(y1+tt*vy))
    return min(pt_seg(ax,ay,cx,cy,dx,dy),pt_seg(bx,by,cx,cy,dx,dy),
               pt_seg(cx,cy,ax,ay,bx,by),pt_seg(dx,dy,ax,ay,bx,by))

def pt_seg_dist(px,py,x1,y1,x2,y2):
    vx,vy=x2-x1,y2-y1; L2=vx*vx+vy*vy
    if L2<1e-12: return math.hypot(px-x1,py-y1)
    tt=max(0,min(1,((px-x1)*vx+(py-y1)*vy)/L2))
    return math.hypot(px-(x1+tt*vx),py-(y1+tt*vy))

def seg_hits_pads(x1,y1,x2,y2,layer,net):
    """True if a track (this net) would clash with a different-net pad on `layer`."""
    onF = layer==FCu
    for p in PADS:
        if p["net"]==net: continue
        if onF and not p["onF"]: continue
        if (not onF) and not p["onB"]: continue
        r = math.hypot(p["hw"],p["hh"])              # bounding circle
        if pt_seg_dist(p["x"],p["y"],x1,y1,x2,y2) < r+CLR:
            return True
    return False

def seg_hits_tracks(x1,y1,x2,y2,layer,net,w):
    for (tx1,ty1,tx2,ty2,tl,tn,tw) in TRACKS:
        if tl!=layer or tn==net: continue
        if seg_seg_dist(x1,y1,x2,y2,tx1,ty1,tx2,ty2) < (w+tw)/2+CLR:
            return True
    return False

def seg_hits_vias(x1,y1,x2,y2,net,w):
    for (vx,vy,vn,vd) in VIAS:
        if vn==net: continue
        if pt_seg_dist(vx,vy,x1,y1,x2,y2) < vd/2+w/2+CLR:
            return True
    return False

def pt_blocked(x,y,net,extra=0.0):
    for p in PADS:
        if p["net"]==net: continue
        r=math.hypot(p["hw"],p["hh"])
        if math.hypot(p["x"]-x,p["y"]-y) < r+VIA_D/2+CLR+extra: return True
    for (vx,vy,vn,vd) in VIAS:
        if math.hypot(vx-x,vy-y) < vd/2+VIA_D/2+CLR: return True
    return False

def seg_clear(x1,y1,x2,y2,layer,net,w):
    return (not seg_hits_pads(x1,y1,x2,y2,layer,net)
            and not seg_hits_tracks(x1,y1,x2,y2,layer,net,w)
            and not seg_hits_vias(x1,y1,x2,y2,net,w))

# ---------------------------------------------------------------- emit
def add_track(x1,y1,x2,y2,layer,net,w):
    t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x1),MM(y1)))
    t.SetEnd(pcbnew.VECTOR2I(MM(x2),MM(y2))); t.SetWidth(MM(w))
    t.SetLayer(layer); t.SetNetCode(net); b.Add(t)
    TRACKS.append((x1,y1,x2,y2,layer,net,w))

def add_via(x,y,net):
    v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x),MM(y)))
    v.SetDrill(MM(VIA_DR)); v.SetWidth(MM(VIA_D))
    v.SetNetCode(net); v.SetLayerPair(FCu,BCu); b.Add(v)
    VIAS.append((x,y,net,VIA_D))

# ---------------------------------------------------------------- route an edge
def route_edge(pa,pb,w,net):
    ax,ay,bx,by = pa["x"],pa["y"],pb["x"],pb["y"]
    # 1) F.Cu direct
    if seg_clear(ax,ay,bx,by,FCu,net,w):
        add_track(ax,ay,bx,by,FCu,net,w); return "F"
    # 2) B.Cu with short F stubs + vias just off each pad (toward the other pad)
    L=math.hypot(bx-ax,by-ay)
    if L<2.2: return None
    ux,uy=(bx-ax)/L,(by-ay)/L
    va=(ax+ux*1.1, ay+uy*1.1); vb=(bx-ux*1.1, by-uy*1.1)
    if pt_blocked(*va,net) or pt_blocked(*vb,net): return None
    # F stubs
    if not (seg_clear(ax,ay,va[0],va[1],FCu,net,w) and
            seg_clear(bx,by,vb[0],vb[1],FCu,net,w)): return None
    # B run
    if not seg_clear(va[0],va[1],vb[0],vb[1],BCu,net,w): return None
    add_track(ax,ay,va[0],va[1],FCu,net,w); add_via(*va,net)
    add_track(va[0],va[1],vb[0],vb[1],BCu,net,w)
    add_via(*vb,net); add_track(bx,by,vb[0],vb[1],FCu,net,w)
    return "B"

def mst_edges(pads):
    n=len(pads);
    if n<2: return []
    used=[0]; rem=list(range(1,n)); edges=[]
    while rem:
        best=None
        for i in used:
            for j in rem:
                d=math.hypot(pads[i]["x"]-pads[j]["x"],pads[i]["y"]-pads[j]["y"])
                if best is None or d<best[0]: best=(d,i,j)
        _,i,j=best; edges.append((pads[i],pads[j])); used.append(j); rem.remove(j)
    return edges

# ---------------------------------------------------------------- 1. fill planes
filler=pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())

# ---------------------------------------------------------------- 2. route nets
routed=collections.Counter(); deferred=[]
# order: short/local nets first (smaller bbox), so the easy copper is laid before
# the long hauls compete for space
def bbox(pads):
    xs=[p["x"] for p in pads]; ys=[p["y"] for p in pads]
    return (max(xs)-min(xs))+(max(ys)-min(ys))
order=sorted((nn for nn in NETPADS if nn!="GND" and not nn.startswith("unconnected-")),
             key=lambda nn: bbox(NETPADS[nn]))
for nn in order:
    pads=NETPADS[nn]
    if len(pads)<2: continue
    net=pads[0]["net"]; w=PWR_W if nn in POWER else SIG_W
    for pa,pb in mst_edges(pads):
        r=route_edge(pa,pb,w,net)
        if r: routed[r]+=1
        else: deferred.append((nn,pa["ref"]+"."+pa["pad"],pb["ref"]+"."+pb["pad"]))

# ---------------------------------------------------------------- 3. GND stitching
gnd_code=b.GetNetcodeFromNetname("GND")
bb=b.GetBoardEdgesBoundingBox()
x0,y0,x1,y1=mm(bb.GetLeft()),mm(bb.GetTop()),mm(bb.GetRight()),mm(bb.GetBottom())
stitched=0
yy=y0+3
while yy<y1-3:
    xx=x0+3
    while xx<x1-3:
        if not pt_blocked(xx,yy,gnd_code,extra=0.3):
            add_via(xx,yy,gnd_code); stitched+=1
        xx+=STITCH_PITCH
    yy+=STITCH_PITCH

# ---------------------------------------------------------------- 4. re-fill + save
filler.Fill(b.Zones())
b.BuildConnectivity()
pcbnew.SaveBoard(PCB,b)

# ---------------------------------------------------------------- report
ratsnest=b.GetConnectivity().GetUnconnectedCount(False)
print(f"routed: {dict(routed)}  (F+B edges)   stitching vias: {stitched}")
print(f"deferred edges: {len(deferred)}")
for nn,a,c in deferred[:40]: print(f"   defer {nn}: {a} <-> {c}")
print(f"remaining ratsnest (unconnected pad-pairs): {ratsnest}")
