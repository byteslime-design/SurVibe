"""SurVibe Rev X1: our own mainboard, 9.7 mm thick, no forehead. Units mm, X right, Y up, Z back=0 -> glass.
Panel: Focus LCDs E43RB1-FW405-C (62.5 x 105.55 x 4.2). Mainboard placement comes from ../pcb_main/placement.json."""
import json, os, math
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__))
PL = json.load(open(os.path.join(HERE, "..", "pcb_main", "placement.json")))
FONT = os.path.join(HERE, "fonts", "BagelFatOne-Regular.ttf")
PW, PH, PT = 62.5, 105.55, 4.2
AW, AH = 56.16, 93.6
FLAP, SHEET, LAYER = 0.8, 0.2, 4.5
BACK = FLAP + SHEET
T = round(BACK + LAYER + PT, 2)           # 9.7
ZP = BACK + LAYER                          # panel back
FR = 2.2
W, H, R = round(PW + 0.2 + 2 * FR, 2), round(PH + 0.2 + 2 * FR, 2), 7.0
Z0 = BACK + 0.05                           # board / battery floor
PCB_T = 0.8
CAP = 13.0
CAPY = H / 2 - CAP
HINGE, AXZ = CAPY, 1.0
BW, BH = PL["W"], PL["H"]
BCY = -(H / 2 - FR) + 0.3 + BH / 2         # board centre (device y)
def bxy(x, y): return x, BCY - y           # board coords (y down) -> device coords
BAT = dict(w=50.0, h=50.0, t=4.0)
BAT_Y0 = BCY + BH / 2 + 1.0
CAM = (-20.0, CAPY + 6.0); ANT = (12.0, CAPY + 5.6, 35.0, 9.0); LRA = (-10.4, CAPY + 6.0)
AL, OR = "#5f6266", "#d97757"
HEIGHT = {"U1": 2.4, "J1": 3.16, "J3": 2.0, "J4": 2.0, "J5": 2.5, "J6": 1.4, "SW": 1.8, "U": 1.0, "L": 1.2, "C": 0.9, "R": 0.5, "D": 1.1, "J2": 0.5, "J7": 0.5, "J8": 0.5}

def box(w, l, h, x, y, z, r=0.0):
    s = cq.Workplane("XY").rect(w, l).extrude(h)
    if r > 0: s = s.edges("|Z").fillet(r)
    return s.translate((x, y, z))
def cyl(d, h, x, y, z, axis="Z"):
    dv = {"Z": (0, 0, 1), "X": (1, 0, 0), "Y": (0, 1, 0)}[axis]
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*dv)))
def yslab(y0, y1, z0=-5, z1=20): return box(400, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0)

parts = []
def add(n, s, c, layer, ex, d, metal=False, op=1.0, mesh=None):
    parts.append(dict(name=n, shape=s, color=c, layer=layer, explode=ex, desc=d, metal=metal, opacity=op, mesh=mesh))

ENV = box(W, H, T, 0, 0, 0, R).faces(">Z").edges().fillet(1.5).faces("<Z").edges().fillet(2.5)
CAVS = box(PW + 0.2, PH + 0.2, T + 1, 0, 0, FLAP, 2.2)
frame = ENV.intersect(box(400, 400, T + 1 - FLAP, 0, 0, FLAP)).cut(CAVS)
cap = ENV.intersect(yslab(CAPY, 300)).cut(CAVS.intersect(yslab(CAPY, 300, BACK, 99)))
frame = frame.intersect(yslab(-300, CAPY))
back = ENV.intersect(box(400, 400, FLAP, 0, 0, 0))
flap = back.intersect(yslab(-300, HINGE))

# ---------- mainboard (from the real KiCad placement)
board = box(BW, BH, PCB_T, 0, BCY, Z0, 1.5)
sx, sy, sw, sh = PL["spk"]
board = board.cut(box(sw, sh, 5, *bxy(sx, sy), -1, 1.0))
comps = None; big = {}
for c in PL["comps"]:
    ref = c["ref"]
    h = HEIGHT.get(ref, HEIGHT.get("SW" if ref.startswith("SW") else ref[0], 0.8))
    x0, x1 = c["x0"], c["x1"]; y0, y1 = c["y0"], c["y1"]
    shrink = 0.4 if ref[0] in "RC" else 0.25
    cx, cy = bxy((x0 + x1) / 2, (y0 + y1) / 2)
    w_, l_ = max(0.4, x1 - x0 - shrink), max(0.4, y1 - y0 - shrink)
    if ref == "J1": w_, l_ = 8.94, 7.35; cy = BCY - BH / 2 - 0.6 + l_ / 2
    s = box(w_, l_, h, cx, cy, Z0 + PCB_T)
    if ref in ("U1", "J1", "J3", "J4", "J5", "J6") or ref.startswith("SW"): big[ref] = (s, cx, cy, w_, l_, h)
    else: comps = s if comps is None else comps.union(s)
STEP = os.path.join(HERE, "..", "pcb_main", "SurVibe_Mainboard_3D.step")
kb = cq.importers.importStep(STEP)
_bb = kb.val().BoundingBox()
kb = kb.translate((-150.0, BCY + 100.0, Z0 - _bb.zmin))   # KiCad board centre is (150, 100); STEP y is flipped
add("SurVibe Mainboard (KiCad 3D)", kb, "#1f6f43", "board", 10,
    "Exported straight from KiCad with the real 3D model of every part: 61 x 40 mm, 4-layer, 0.8 mm. ESP32-P4 module, USB-C, microSD, display / touch / camera "
    "connectors, BQ24074 charger, TPS63001 3.3 V, TPS61040 backlight, ICS-43434 mic, MAX98357A amp, DRV2605L haptics, MAX17048 gauge, side switches.", mesh="board")
# speaker in the board cut-out, mic port
spx, spy = bxy(sx, sy)
add("Speaker 15x11", box(15.0, 11.0, 2.5, spx, spy, Z0, 1.5), "#3a3d42", "board", 6, "Same Sky CMS-151125-18SP-X8, 15 x 11 x 2.5 mm, 1 W. Fires out of the grille on the bottom edge.")
# ---------- battery, camera, antenna, LRA
add("Battery ~1000 mAh", box(BAT["w"], BAT["h"], BAT["t"], 0, BAT_Y0 + BAT["h"] / 2, Z0, 1.5), "#8f9399", "battery", -8,
    "LiPo 4.0 x 50 x 50 mm (405050 size, ~1000 mAh), soldered to the board's BATTERY pads.", metal=True)
add("Camera cover glass", cyl(9.2, 0.4, CAM[0], CAM[1], 0.0), "#9fc4dd", "cap", -2, "0.4 mm glass disc set flush into the orange cap.", op=0.45)
add("Camera (OV5647)", box(8.5, 8.5, 5.0 - 0.6, CAM[0], CAM[1], 1.05).union(cyl(7.0, 0.6, CAM[0], CAM[1], 0.45)), "#2a2c30", "board", -6,
    "OV5647 camera head, 8.5 x 8.5 x 5 mm, on a long ribbon (Waveshare RPi FPC Camera).")
fx0, fx1 = CAM[0] - 8.0, CAM[0] + 8.0
add("Camera ribbon", box(16.0, CAM[1] - 4.5 - (BCY + BH / 2 - 1.0), 0.12, CAM[0], (CAM[1] - 4.5 + BCY + BH / 2 - 1.0) / 2, Z0 + BAT["t"] + 0.07), "#c08a2c", "board", -4,
    "16 mm flat ribbon lies on top of the battery down to the board's camera connector (extra length z-folded).")
add("Wi-Fi antenna (flex)", box(ANT[2], ANT[3], 0.1, ANT[0], ANT[1], Z0), "#e1b23a", "board", -6, "Molex 146153-0100 flex antenna (100 mm cable to the module's IPEX), behind the orange resin.")
add("LRA haptic", cyl(8.0, 2.5, LRA[0], LRA[1], Z0), "#9a9ea4", "board", -6, "8 x 2.5 mm LRA, wired to the board's LRA pads.", metal=True)
add("4.3in touch panel", box(PW, PH, PT, 0, 0, ZP, 2.0), "#050607", "screen", 26,
    "Focus LCDs E43RB1-FW405-C: 4.3\" 480x800 MIPI-DSI IPS, GT911 touch, 62.5 x 105.55 x 4.2 mm. Its ribbons fold back to the board.")
add("Screen (active area)", box(AW, AH, 0.03, 0, 0, T + 0.005, 0.5), "#0d1015", "screen", 26, "Lit area 56.16 x 93.6 mm.")
# ---------- frame openings
win = cyl(9.4, 3, CAM[0], CAM[1], -1)
cut = None
def addcut(s):
    global cut; cut = s if cut is None else cut.union(s)
_, ux, uy, uw, ul, uh = big["J1"]; addcut(box(9.4, 6, 3.6, ux, -H / 2, Z0 + PCB_T - 0.2, 1.4))
_, dx, dy, dw, dl, dh = big["J6"]; addcut(box(12.0, 6, 1.4, dx, -H / 2, Z0 + PCB_T, 0.3))
for i in range(5): addcut(cyl(1.0, 6, spx - 5 + 2.5 * i, -H / 2 - 1, Z0 + 1.3, axis="Y"))     # speaker grille
mx, my = bxy(9.8, 18.2); addcut(cyl(0.9, 6, mx, -H / 2 - 1, Z0 + 0.5, axis="Y"))                  # mic port
keyz = Z0 + PCB_T + 0.9
keys = []
for ref, nm in (("SW1", "Power"),):
    _, kx, ky, kw, kl, kh = big[ref]
    addcut(box(6, 4.2, 2.6, -W / 2, ky, keyz - 1.3, 0.8))
    keys.append((nm, ky))
frame = frame.cut(cut).cut(win)
cap = cap.cut(win)
eng = cq.Workplane("XY").text("SurPack", 6.5, 0.35, fontPath=FONT, halign="center", valign="center").mirror("YZ").translate((16.0, (CAPY + H / 2 - FR) / 2 - 0.3, -0.05))
cap = cap.cut(eng)
hc = cyl(1.8, 400, -200, HINGE, AXZ, axis="X")
frame, cap = frame.cut(hc), cap.cut(cyl(2.6, 400, -200, HINGE, AXZ, axis="X"))
add("Aluminium frame", frame, AL, "body", 0, "Space-grey anodised aluminium frame: USB-C, microSD slot, speaker grille and mic hole on the bottom edge; power key in the bottom-left corner.", metal=True)
add("Orange antenna cap", cap, OR, "cap", 0, "Claude-orange resin (#D97757) cap: Wi-Fi antenna, camera and the haptic motor live behind it. 'SurPack' engraved in Bagel Fat One.")
for nm, ky in keys:
    add(f"{nm} key", box(2.2, 3.6, 2.0, -W / 2 + 0.3, ky, keyz - 1.0, 0.9), AL, "body", 0, "Power key, bottom-left corner: tap to wake / sleep, hold to turn off. Volume is in the on-screen OS.", metal=True)
sheet = box(PW, PH, SHEET, 0, 0, FLAP, 2.0).intersect(yslab(-300, HINGE - 1.4))
add("Inner cover sheet", sheet, "#1c1d20", "body", -10, "0.2 mm black anodised aluminium sheet: what you see when the kickstand is open.")
fl = flap.cut(hc).cut(box(16, 2.0, 0.5, 0, -H / 2 + 4, -0.01, 0.8))
fl = fl.cut(cq.Workplane("XY").text("Made by Anirudh Suresh", 3.0, 0.25, kind="bold", halign="center", valign="center").translate((0, -10, FLAP - 0.25)))
add("Aluminium kickstand (whole back)", fl, AL, "stand", -20, "0.8 mm aluminium back below the cap; swings out ~30°. 'Made by Anirudh Suresh' engraved inside.", metal=True)
add("Hinge pin + knuckles", cyl(1.6, PW - 4, -(PW - 4) / 2, HINGE, AXZ, axis="X").cut(cyl(0.8, PW, -PW / 2, HINGE, AXZ, axis="X")).union(cyl(0.8, PW - 4, -(PW - 4) / 2, HINGE, AXZ, axis="X")),
    "#9a9ea4", "stand", -20, "0.8 mm steel pin in 1.6 mm knuckles along the cap's lower edge.", metal=True)

def posed(p, open_):
    if p["layer"] == "stand" and open_:
        return p["shape"].rotate((0, HINGE, AXZ), (1, HINGE, AXZ), 30)
    return p["shape"]

if __name__ == "__main__":
    import itertools, sys
    res = {}
    for open_ in (False, True):
        bad = []
        S = [(p["name"], posed(p, open_)) for p in parts]
        for (an, a), (bn, c) in itertools.combinations(S, 2):
            try: v = a.intersect(c).val().Volume()
            except Exception: v = 0
            if v > 0.01 and "active area" not in an + bn: bad.append((an, bn, round(v, 2)))
        res["open" if open_ else "closed"] = bad
        print("OPEN" if open_ else "CLOSED", "collisions:", bad)
    bb = cq.Compound.makeCompound([s for p in parts for s in p["shape"].vals()]).BoundingBox()
    print(f"overall {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}")
    out = []
    R_ = f"{HERE}/revx_out"; os.makedirs(f"{R_}/step/parts", exist_ok=True); os.makedirs(f"{R_}/stl/parts", exist_ok=True)
    assy = cq.Assembly(name="SurVibe_RevX1"); allp = []
    for p in parts:
        c = p["color"].lstrip("#"); rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"]).strip("_")
        assy.add(p["shape"], name=safe, color=cq.Color(*rgb, p["opacity"]))
        cq.exporters.export(p["shape"], f"{R_}/step/parts/{safe}.step")
        cq.exporters.export(p["shape"], f"{R_}/stl/parts/{safe}.stl", tolerance=0.02, angularTolerance=0.15)
        allp += p["shape"].vals()
        if p.get("mesh") == "board":
            G = json.load(open("/tmp/board_mesh.json"))
            bx = [x for g in G for x in g["v"][0::3]]; by = [y for g in G for y in g["v"][1::3]]; bz = [z for g in G for z in g["v"][2::3]]
            ox, oy, oz = -150.0, BCY + 100.0, Z0 - min(bz)
            buckets = {}
            for g in G:
                c = g["color"].lstrip("#"); r_, g_, b_ = (int(c[k:k + 2], 16) for k in (0, 2, 4))
                lum = (r_ + g_ + b_) / 3
                key = ("PCB (green solder mask)", "#1d5a3c", False) if g_ > r_ + 10 and g_ > b_ else \
                      ("Gold pads + pins", "#c8a24a", True) if r_ > 150 and b_ < 120 else \
                      ("Metal parts (module shield, USB-C, connectors)", "#b9bcc1", True) if lum > 120 else \
                      ("Capacitors", "#7a5a3a", False) if r_ > g_ + 15 else ("Chips + black plastic", "#1b1c1f", False)
                bk = buckets.setdefault(key, {"v": [], "t": []}); off = len(bk["v"]) // 3
                v = g["v"]; bk["v"] += [round(v[k] + (ox, oy, oz)[k % 3], 3) for k in range(len(v))]; bk["t"] += [t + off for t in g["t"]]
            for (nm, col, met), bk in buckets.items():
                out.append(dict(name="Mainboard: " + nm, color=col, layer="board", explode=10, desc=p["desc"], opacity=1.0, metal=met,
                                bbox=[min(bk["v"][0::3]), min(bk["v"][1::3]), min(bk["v"][2::3]), max(bk["v"][0::3]), max(bk["v"][1::3]), max(bk["v"][2::3])], v=bk["v"], t=bk["t"]))
            continue
        verts, tris = [], []
        for s in p["shape"].vals():
            vv, tt = s.tessellate(0.05, 0.3); off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in vv]
            tris += [(a + off, b_ + off, c_ + off) for a, b_, c_ in tt]
        b2 = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"], opacity=p["opacity"], metal=p["metal"],
                        bbox=[b2.xmin, b2.ymin, b2.zmin, b2.xmax, b2.ymax, b2.zmax], v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    assy.save(f"{R_}/step/SurVibe_RevX1.step")
    cq.exporters.export(cq.Compound.makeCompound(allp), f"{R_}/stl/SurVibe_RevX1_whole.stl", tolerance=0.02, angularTolerance=0.15)
    os.makedirs(f"{HERE}/viewer_revx", exist_ok=True)
    json.dump(out, open(f"{HERE}/viewer_revx/parts.json", "w"), separators=(",", ":"))
    json.dump(dict(AXY=HINGE, AXZ=AXZ, W=W, H=H, T=T, size=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 2)], check=res), open(f"{HERE}/viewer_revx/dims.json", "w"))
