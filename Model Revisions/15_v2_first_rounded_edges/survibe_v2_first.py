"""SurVibe v2 - aluminum frame handheld (CadQuery source, all sizes in mm)

Axes: X = right, Y = up (seen from the front), Z = toward you.
"d" below is depth measured from the front of the glass toward the back, so z = -d.
Every board dimension comes from Waveshare's official STEP of the ESP32-P4-WIFI6-Touch-LCD-4.3.
Run:  python survibe_v2.py            -> writes out/*.step and out/*.stl
"""
import cadquery as cq, sys, os
from pathlib import Path
HERE = Path(__file__).parent
OUT = HERE / "out"; OUT.mkdir(exist_ok=True)

# ---------- sizes ----------
GLASS_W, GLASS_H, GLASS_R = 66.8, 114.4, 2.5      # Waveshare drawing, +/-0.1
GLASS_GAP   = 0.15                                 # around the glass, each side
LIP         = 1.9                                  # aluminum you see around the glass
OUT_W = GLASS_W + 2*(GLASS_GAP + LIP)              # 70.9
OUT_H = GLASS_H + 2*(GLASS_GAP + LIP)              # 118.5
OUT_R = 4.6
D_LEDGE   = 0.80      # glass overhang is 0.55 thick -> 0.25 air so the glass never carries load
CAV_X, CAV_Y = 31.10, 55.35                        # half sizes of the inside opening
D_WEB0, D_WEB1 = 10.20, 11.30                      # aluminum plate between the board and the battery
D_STAND   = 11.15     # tops of the board's four standoffs
D_BOSS    = 12.65     # back of the screw bosses (flush with the screw heads)
D_SHELF   = 16.85     # shelf that the back sheet sticks to
D_BACK    = 18.00     # back of the device
SHEET_T, TAPE_T = 1.0, 0.15
REC_X, REC_Y, REC_R = 33.10, 56.90, 3.2            # half sizes of the recess for the sheet
SCREWS = [(-25.0, 43.75), (25.0, 43.75), (-25.0, -48.25), (25.0, -48.25)]
USB_X, USB_D = 8.60, 8.32
BTN_Y, BTN_D = 26.00, 7.89
CAM = (0.0, 44.70)

def box(x0, x1, y0, y1, d0, d1, r=0):
    b = cq.Workplane("XY").box(x1-x0, y1-y0, d1-d0, centered=False).translate((x0, y0, -d1))
    return b.edges("|Z").fillet(r) if r else b
def cyl(x, y, r, d0, d1):
    return cq.Workplane("XY").circle(r).extrude(d1-d0).translate((x, y, -d1))
def rrect(hx, hy, r, d0, d1):
    return box(-hx, hx, -hy, hy, d0, d1, r)

# ---------- 1. aluminum frame ----------
def frame(engrave=True):
    f = rrect(OUT_W/2, OUT_H/2, OUT_R, 0, D_BACK)
    f = f.faces(">Z").edges().fillet(0.9)
    f = f.faces("<Z").edges().fillet(2.0)
    f = f.cut(rrect(GLASS_W/2+GLASS_GAP, GLASS_H/2+GLASS_GAP, GLASS_R+GLASS_GAP, -1, D_LEDGE))   # glass pocket
    f = f.cut(rrect(CAV_X, CAV_Y, 3.0, 0, D_WEB0))          # front room: screen + board
    f = f.cut(rrect(CAV_X, CAV_Y-0.45, 3.0, D_WEB1, D_BACK+1))   # back room: battery + speaker
    f = f.cut(rrect(REC_X, REC_Y, REC_R, D_SHELF, D_BACK+1))     # recess for the orange sheet
    # screw bosses, flush with the countersunk heads
    for x, y in SCREWS:
        s = 1 if x > 0 else -1; t = 1 if y > 0 else -1
        b = cyl(x, y, 3.6, D_WEB0, D_BOSS)
        b = b.union(box(min(x, s*CAV_X), max(x, s*CAV_X), y-3.6, y+3.6, D_WEB0, D_BOSS))
        f = f.union(b)
    # locating rib between battery and speaker
    f = f.union(box(-13, 11.5, -27.5, -26.5, D_WEB1-0.1, D_WEB1+2.4))
    # windows through the plate
    W = lambda x0,x1,y0,y1,r=1.6: box(x0, x1, y0, y1, D_WEB0-0.2, D_WEB1+0.2, r)
    f = f.cut(W(-CAV_X, -21.8, -30.6, 39.7))                # 40-pin header + clock-battery socket
    f = f.cut(W(-24.0, -14.0, -30.6, -20.6))                # battery plug
    f = f.cut(W(12.5, CAV_X, -35.4, -27.2))                 # speaker plug
    f = f.cut(W(3.1, 14.1, -CAV_Y, -46.4)); f = f.cut(W(-14.1, -3.1, -CAV_Y, -46.4))   # USB-C shells
    f = f.cut(W(-6.6, 9.5, 26.3, 39.7))                     # camera ribbon
    ant = W(6.6, CAV_X, 29.0, CAV_Y-0.45, 2.0)              # Wi-Fi antenna: no metal behind it
    ant = ant.cut(cyl(25, 43.75, 3.6, 9, 14)).cut(box(25, 32, 40.15, 47.35, 9, 14))
    f = f.cut(ant)
    # shallow pocket over the processor and screen connector (thermal pad sits here)
    f = f.cut(box(-10.2, 10.2, -14.6, 18.0, D_WEB0-0.1, D_WEB0+0.30, 2.0))
    # seats and holes for the four M2.5 x 5 countersunk screws
    for x, y in SCREWS:
        f = f.cut(cyl(x, y, 3.35, D_WEB0-0.1, D_STAND))
        f = f.cut(cyl(x, y, 1.40, D_WEB0, D_BOSS+1))
        cs = cq.Workplane("XY").circle(2.55).workplane(offset=1.15).circle(1.40).loft().translate((x, y, -D_BOSS))
        f = f.cut(cs)
    # bottom edge: two USB-C openings, eight speaker holes, two mic holes
    pl = cq.Plane(origin=(0, -OUT_H/2-1, 0), xDir=(1, 0, 0), normal=(0, 1, 0))   # local y = -Z = +d
    for x in (USB_X, -USB_X):
        f = f.cut(cq.Workplane(pl).center(x, USB_D).slot2D(12.6, 6.9).extrude(6))
    f = f.cut(cq.Workplane(pl).pushPoints([(-10.5+3*i, 14.1) for i in range(8)]).circle(0.75).extrude(6.5))
    f = f.cut(cq.Workplane(pl).pushPoints([(-27.4, 7.9), (27.4, 7.9)]).circle(0.75).extrude(6))
    # right edge: power key hole, room for its flange, and the name
    pr = cq.Plane(origin=(CAV_X, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))        # local y = +Z = -d
    f = f.cut(cq.Workplane(pr).center(BTN_Y, -BTN_D).slot2D(9.3, 3.7).extrude(8))
    f = f.cut(box(CAV_X-1, 32.90, 19.6, 32.4, 0.3, D_WEB0))
    if engrave:
        pt = cq.Plane(origin=(OUT_W/2, -14.0, -8.4), xDir=(0, 1, 0), normal=(1, 0, 0))
        t = cq.Workplane(pt).text("SurVibe", 9.5, -0.3, combine=False, fontPath=str(HERE/"BagelFatOne-Regular.ttf"),
                                  halign="center", valign="center")
        f = f.cut(t)
    return f

# ---------- 2. orange back sheet ----------
def back_sheet():
    s = rrect(REC_X-0.15, REC_Y-0.15, REC_R-0.15, D_SHELF+TAPE_T, D_SHELF+TAPE_T+SHEET_T)
    s = s.cut(cyl(*CAM, 4.0, D_SHELF-1, D_BACK+1))
    s = s.faces("<Z").edges("%CIRCLE").edges(cq.selectors.BoxSelector((-6, 38, -19), (6, 51, -17))).chamfer(0.4)
    t = (cq.Workplane(cq.Plane(origin=(0, -20, -(D_SHELF+TAPE_T)), xDir=(1, 0, 0), normal=(0, 0, 1)))
         .text("Made by Anirudh Suresh", 4.2, -0.25, combine=False, fontPath=str(HERE/"BagelFatOne-Regular.ttf")))
    return s.cut(t)

# ---------- 3. power key ----------
def power_key():
    ph = cq.Plane(origin=(32.7, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
    k = cq.Workplane(ph).center(BTN_Y, -BTN_D).slot2D(9.0, 3.4).extrude(3.15).faces(">X").edges().fillet(0.35)
    k = k.union(box(31.5, 32.7, BTN_Y-5.6, BTN_Y+5.6, 5.3, 10.0))
    return k.union(box(30.5, 31.5, BTN_Y-1.5, BTN_Y+1.5, BTN_D-1.1, BTN_D+1.1))

# ---------- bought parts ----------
def battery():      # EHAO 504050, 5 x 40 x 50, cable on the short side
    b = box(-20.4, 29.6, -25.8, 14.2, D_WEB1+0.10, D_WEB1+5.10, 0)
    return b.edges("|X or |Z").fillet(0.8)
def speaker():      # box that ships with the board: ~25 x 25 x 4.5, estimated from Waveshare's photo
    return box(-12.5, 12.5, -53.8, -28.8, D_WEB1+0.2, D_WEB1+4.7, 0.6)
def camera():       # OV5647 head 8.5 x 8.5 x ~5 on its ribbon, head taped to the shelf
    x, y = CAM
    c = box(x-4.25, x+4.25, y-4.25, y+4.25, D_WEB1+0.2, D_WEB1+3.0)
    c = c.union(cyl(x, y, 3.3, D_WEB1+2.8, D_WEB1+5.2))
    c = c.cut(cyl(x, y, 1.2, D_WEB1+4.6, D_WEB1+6))
    pts = [(26.4, 8.6), (28.5, 8.6), (39.0, D_WEB1+0.02), (48.9, D_WEB1+0.02),
           (48.9, D_WEB1+0.20), (39.0, D_WEB1+0.20), (28.5, 8.78), (26.4, 8.78)]
    r = cq.Workplane("YZ").polyline([(p[0], -p[1]) for p in pts]).close().extrude(4.25, both=True)
    return c.union(r)
def screw(x, y):    # M2.5 x 5 countersunk
    h = cq.Workplane("XY").circle(2.35).workplane(offset=1.05).circle(1.25).loft().translate((x, y, -D_BOSS+0.05))
    return h.union(cyl(x, y, 1.25, D_BOSS-5.0, D_BOSS-1.05)).cut(cyl(x, y, 0.8, D_BOSS-0.8, D_BOSS+1))
def thermal_pad():
    return box(-7.5, 7.5, -3.5, 16.0, 9.67, D_WEB0+0.30)
def tape():
    t = rrect(REC_X-0.3, REC_Y-0.3, REC_R-0.3, D_SHELF, D_SHELF+TAPE_T)
    return t.cut(rrect(CAV_X+0.1, CAV_Y-0.35, 3.0, 0, 30))

COL = dict(frame=(.36,.37,.39), back_sheet=(.85,.467,.341), power_key=(.85,.467,.341), battery=(.80,.80,.78),
           speaker=(.07,.07,.08), camera=(.09,.09,.10), screw=(.70,.70,.72), thermal_pad=(.55,.62,.75), tape=(.93,.93,.90))

def parts():
    p = dict(frame=frame(), back_sheet=back_sheet(), power_key=power_key(), battery=battery(), speaker=speaker(),
             camera=camera(), thermal_pad=thermal_pad(), tape=tape())
    for i, (x, y) in enumerate(SCREWS): p[f"screw_{i+1}"] = screw(x, y)
    return p

if __name__ == "__main__":
    P = parts()
    for n, w in P.items():
        s = w.val(); b = s.BoundingBox()
        print(f"{n:12s} valid={s.isValid()} solids={len(w.solids().vals())} {b.xlen:.2f} x {b.ylen:.2f} x {b.zlen:.2f}  vol {w.val().Volume()/1000:.2f} cm3")
        cq.exporters.export(w, str(OUT/f"{n}.step"))
        cq.exporters.export(w, str(OUT/f"{n}.stl"), tolerance=0.03, angularTolerance=0.15)
