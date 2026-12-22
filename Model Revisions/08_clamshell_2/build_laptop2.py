"""SurVibe Clamshell rev 2: thin lid (bare 4.3" DSI panel), brains in the base, 2x3 edge-to-edge keys,
flush MacBook-style hinge. Closed pose. Units mm. X right, Y back (hinge), Z up."""
import json, os, math
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# Waveshare 4.3-DSI-TOUCH-A (outline 116.5 x 68.9, display 93.6 x 56.16), used landscape. Thickness estimated.
PW, PD, PT = 116.5, 68.9, 5.5
AW, AD = 93.6, 56.16
# ESP32-P4-WIFI6 board (size estimated: measure!)
BW, BD, BH = 55.0, 45.0, 5.0
W, D = 126.0, 82.0
R_PLAN = 9.5
R_H = 3.2                       # hinge barrel radius
AXY, AXZ = D / 2 - R_H, None    # set after TB
OPEN = -110.0
# base stack
FLOOR, TOPW, WALL = 1.2, 1.5, 1.8
BAT = dict(w=60.0, d=36.0, t=7.0)
KB_Z0 = FLOOR + BAT["t"] + 0.2
KB_T = 1.6
SW_H = 3.1                      # Omron B3FS-1000P, 6x6x3.1 mm
CAP_T = 2.0
TB = round(KB_Z0 + KB_T + SW_H + CAP_T + 0.2, 2)       # 15.3
AXZ = TB
TL = round(PT + 1.3, 2)                                  # 6.8
# 2x3 key grid (edge to edge)
GAPK = 0.4
DECK_X0, DECK_X1 = -W / 2 + 5.0, W / 2 - 5.0
DECK_Y0, DECK_Y1 = -D / 2 + 5.0, AXY - R_H - 3.5
KW = (DECK_X1 - DECK_X0 - 2 * GAPK) / 3
KD = (DECK_Y1 - DECK_Y0 - GAPK) / 2
GRID = [["Deny", "Record", "Approve"], ["Volume down", "Home", "Volume up"]]   # front row, back row
ICON = {"Deny": "cross", "Record": "mic", "Approve": "check", "Volume down": "minus", "Home": "home", "Volume up": "plus"}
DESC = {"Deny": "✗ Deny: tells the agent NO.", "Record": "🎙 Hold to talk to your agent (board's built-in mic).",
        "Approve": "✓ Approve: tells the agent YES.", "Home": "⌂ Home: every running task at a glance.",
        "Volume down": "− Volume down.", "Volume up": "+ Volume up."}


def rrect(w, l, h, r, x=0, y=0, z=0):
    s = cq.Workplane("XY").rect(w, l).extrude(h)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s.translate((x, y, z))


def box(w, l, h, x, y, z, r=0.0):
    return rrect(w, l, h, r, x, y, z)


def cyl(d, h, x, y, z, axis="Z"):
    dv = {"Z": (0, 0, 1), "Y": (0, 1, 0), "X": (1, 0, 0)}[axis]
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*dv)))


def bar(x1, y1, x2, y2, w=1.2, h=1.0):
    L = math.hypot(x2 - x1, y2 - y1) + w
    a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return cq.Workplane("XY").center((x1 + x2) / 2, (y1 + y2) / 2).slot2D(L, w, a).extrude(h)


def icon(kind, x, y, z, k=1.6):
    if kind == "check": w = bar(-2.6 * k, 0.1 * k, -0.8 * k, -1.8 * k).union(bar(-0.8 * k, -1.8 * k, 2.8 * k, 2.0 * k))
    elif kind == "cross": w = bar(-2.1 * k, -2.1 * k, 2.1 * k, 2.1 * k).union(bar(-2.1 * k, 2.1 * k, 2.1 * k, -2.1 * k))
    elif kind == "home": w = bar(-2.6 * k, 0.2 * k, 0, 2.8 * k).union(bar(0, 2.8 * k, 2.6 * k, 0.2 * k)).union(bar(-2 * k, 0.6 * k, -2 * k, -2.4 * k)).union(bar(2 * k, 0.6 * k, 2 * k, -2.4 * k)).union(bar(-2 * k, -2.4 * k, 2 * k, -2.4 * k))
    elif kind == "mic": w = bar(0, 0.4 * k, 0, 2.6 * k, 2.2 * k).union(bar(-2.2 * k, 0.6 * k, -1.6 * k, -1.2 * k)).union(bar(2.2 * k, 0.6 * k, 1.6 * k, -1.2 * k)).union(bar(-1.6 * k, -1.2 * k, 1.6 * k, -1.2 * k)).union(bar(0, -1.4 * k, 0, -2.8 * k))
    elif kind == "minus": w = bar(-2.4 * k, 0, 2.4 * k, 0)
    else: w = bar(-2.4 * k, 0, 2.4 * k, 0).union(bar(0, -2.4 * k, 0, 2.4 * k))
    return w.translate((x, y, z))


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer, explode=explode, desc=desc, opacity=opacity, metal=metal))


axis_cyl = lambda r: cyl(2 * r, W + 4, -W / 2 - 2, AXY, AXZ, axis="X")

# ---------------- LID (closed, panel face down) ----------------
LZ0 = TB
lid_env = rrect(W, D, TL, R_PLAN, 0, 0, LZ0).faces(">Z").edges().fillet(3.0).faces("<Z").edges().fillet(0.8)
lid_env = lid_env.cut(axis_cyl(R_H + 0.3))
gy = -D / 2 + 4.6 + PD / 2
lid = lid_env.cut(rrect(PW + 0.4, PD + 0.4, PT + 0.05, 3.0, 0, gy, LZ0 - 0.01))
lid = lid.cut(box(16, 6, 1.2, 0, gy + PD / 2 + 3.2, LZ0 + PT - 1.0))      # channel for the display ribbon toward the hinge
lid = lid.cut(cq.Workplane("XY").text("SurVibe", 10, 0.4, kind="bold", halign="center", valign="center").translate((0, gy, LZ0 + TL - 0.4)))
add("Lid", lid, "#ecebe7", "lid", 34, "Thin white resin lid (6.8 mm) with MacBook curves; 'SurVibe' engraved on top. Its back edge wraps over the hinge barrel so the closed device is one smooth shape.")
add("4.3in DSI panel", rrect(PW, PD, PT, 3.0, 0, gy, LZ0), "#050607", "lid", 34,
    "Waveshare 4.3-DSI-TOUCH-A: 480x800 IPS used landscape, optical-bonded toughened glass, aluminium back. Only a thin flat ribbon leaves it.")
add("Screen (active area)", rrect(AW, AD, 0.03, 0.5, 0, gy, LZ0 + 0.005), "#0d1015", "lid", 34, "Lit area 93.6 x 56.16 mm.")

# ---------------- BASE ----------------
base = rrect(W, D, TB, R_PLAN).faces("<Z").edges().fillet(3.4).faces(">Z").edges().fillet(1.0)
base = base.cut(rrect(W - 2 * WALL, D - 2 * WALL, TB - TOPW + 0.01, R_PLAN - WALL, 0, 0, -0.01))
base = base.cut(rrect(DECK_X1 - DECK_X0 + 0.5, DECK_Y1 - DECK_Y0 + 0.5, 5, 2.6, (DECK_X0 + DECK_X1) / 2, (DECK_Y0 + DECK_Y1) / 2, TB - 3))
base = base.cut(axis_cyl(R_H + 0.25))
# hinge well: wherever the lid sweeps while opening
for a in range(-4, -125, -4):
    base = base.cut(lid_env.rotate((0, AXY, AXZ), (1, AXY, AXZ), a))
base = base.cut(cyl(10.0, 36, -18, -D / 2 - 2.6, TB + 2.0, axis="X"))       # thumb scoop
for yy in (-6.0, 6.0):                                                      # USB-C (charge/program) on the left side
    base = base.cut(cq.Workplane("XY").box(8, 9.6, 3.8).edges("|X").fillet(1.7).translate((-W / 2 + 1, yy, FLOOR + 3.0)))
POSTS = [(-55, -30), (55, -30), (-55, 26), (55, 26)]
for x, y in POSTS:
    base = base.union(cyl(5.0, KB_Z0 - FLOOR, x, y, FLOOR).cut(cyl(1.8, 20, x, y, FLOOR)))
add("Base shell", base, "#ecebe7", "base", 0, "White sanded SLA resin. Rounded MacBook underside, crisp top edge, one big key opening, a thumb scoop to open the lid, and a hinge well at the back.")

bp = rrect(W - 2 * WALL - 0.3, D - 2 * WALL - 0.3, FLOOR, R_PLAN - WALL - 0.15)
for x, y in POSTS:
    bp = bp.cut(cyl(2.4, 5, x, y, -1)).cut(cyl(4.2, 0.9, x, y, -0.01))
bp = bp.cut(cq.Workplane("XY").text("Made by Anirudh Suresh", 4.0, 0.3, kind="bold", halign="center", valign="center").translate((0, 12, FLOOR - 0.3)))
add("Base bottom plate", bp, "#e4e3df", "base", -24, "Removable bottom, 4 screws. Easter egg: 'Made by Anirudh Suresh' engraved on the inside.")
feet = None
for x, y in [(-50, -30), (50, -30), (-50, 30), (50, 30)]:
    f = cyl(8.0, 0.8, x, y, -0.8); feet = f if feet is None else feet.union(f)
add("Rubber feet (x4)", feet, "#bdbdbb", "base", -24, "Grippy feet.")

add("Battery 2000 mAh", rrect(BAT["w"], BAT["d"], BAT["t"], 1.5, -30.6, 4.0, FLOOR), "#8f9399", "base", -12,
    "Adafruit #2011, 60 x 36 x 7 mm. Low in the base so the open device never tips.", metal=True)
add("ESP32-P4-WIFI6 board", box(BW, BD, BH, 31.0, -1.0, FLOOR), "#1f4f8f", "base", -12,
    "The brain ($13.99): ESP32-P4 + ESP32-C6 (Wi-Fi 6 / BLE 5), microphone, speaker header, MIPI-DSI for the screen. Size is an estimate: measure it.")
kb = rrect(DECK_X1 - DECK_X0 - 4, DECK_Y1 - DECK_Y0 - 4, KB_T, 3.0, (DECK_X0 + DECK_X1) / 2, (DECK_Y0 + DECK_Y1) / 2, KB_Z0)
add("Key board (your PCB)", kb, "#1f6f43", "keys", 8, "Your custom PCB under the whole key grid: six low-profile tactile switches.")
sw = None
for r, row in enumerate(GRID):
    for c, nm in enumerate(row):
        x = DECK_X0 + KW / 2 + c * (KW + GAPK); y = DECK_Y0 + KD / 2 + r * (KD + GAPK)
        s = box(6.0, 6.0, SW_H - 0.6, x, y, KB_Z0 + KB_T).union(cyl(3.0, 0.6, x, y, KB_Z0 + KB_T + SW_H - 0.6))
        sw = s if sw is None else sw.union(s)
        cap = rrect(KW, KD, CAP_T, 2.4, x, y, TB - 0.2 - CAP_T).faces(">Z").edges().fillet(0.5)
        cap = cap.cut(icon(ICON[nm], x, y, TB - 0.2 - 0.35))
        add(f"{nm} key", cap, "#f5f4f1", "keys", 20, DESC[nm] + " Big edge-to-edge key in a 2 x 3 grid, flush with the deck so the closed lid never presses it.")
add("Tactile switches (x6)", sw, "#2a2c30", "keys", 8, "Omron B3FS-1000P low-profile 6x6 switches (3.1 mm): crisp click, thin base.")

clutch = cyl(2 * R_H, W - 2 * R_PLAN, -W / 2 + R_PLAN, AXY, AXZ, axis="X").cut(cyl(2.4, W, -W / 2, AXY, AXZ, axis="X"))
add("Hinge barrel (flush)", clutch, "#e6e5e1", "hinge", 0,
    "Hidden MacBook-style hinge: the barrel sits tangent to the back face so nothing pokes out when closed. Two friction hinges inside its ends hold any angle. "
    "The screen's flat DSI ribbon wraps once around the barrel (like a clock spring) on its way from the lid into the base.")
add("DSI ribbon", box(14, 0.3, 2 * R_H + 1.2, 0, AXY - R_H - 0.45, AXZ - R_H - 0.6).union(box(14, 6.0, 0.3, 0, AXY - R_H - 3.0, AXZ - R_H - 0.9)) if False else
    cyl(2 * R_H + 0.4, 14, -7, AXY, AXZ, axis="X").cut(cyl(2 * R_H + 0.0, 16, -8, AXY, AXZ, axis="X")), "#c48a2b", "hinge", 0,
    "22-pin MIPI-DSI flat flex cable, wrapped around the hinge barrel so it bends gently every time the lid opens.")

LID_LAYER = "lid"


def posed(p, open_):
    if p["layer"] == LID_LAYER and open_:
        return p["shape"].rotate((0, AXY, AXZ), (1, AXY, AXZ), OPEN)
    return p["shape"]


if __name__ == "__main__":
    import shutil
    R = f"{OUT}/laptop2_out"
    os.makedirs(f"{R}/step/parts", exist_ok=True); os.makedirs(f"{R}/stl/parts", exist_ok=True)
    assy = cq.Assembly(name="SurVibe_Clamshell"); allp, out = [], []
    for p in parts:
        c = p["color"].lstrip("#"); rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"]).strip("_")
        sh = posed(p, True)
        assy.add(sh, name=safe, color=cq.Color(*rgb, p["opacity"]))
        cq.exporters.export(sh, f"{R}/step/parts/{safe}.step")
        cq.exporters.export(sh, f"{R}/stl/parts/{safe}.stl", tolerance=0.02, angularTolerance=0.15)
        allp += sh.vals()
        verts, tris = [], []
        for s in p["shape"].vals():
            v, t = s.tessellate(0.05, 0.3); off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in v]
            tris += [(a + off, b + off, c + off) for a, b, c in t]
        bb = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"], opacity=p["opacity"], metal=p["metal"],
                        bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax], v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    assy.save(f"{R}/step/SurVibe_Clamshell2_open.step")
    cq.exporters.export(cq.Compound.makeCompound(allp), f"{R}/stl/SurVibe_Clamshell2_whole_open.stl", tolerance=0.02, angularTolerance=0.15)
    shutil.copy(__file__, f"{R}/step/")
    os.makedirs(f"{OUT}/viewer_laptop", exist_ok=True)
    json.dump(out, open(f"{OUT}/viewer_laptop/parts.json", "w"), separators=(",", ":"))
    json.dump(dict(AXY=AXY, AXZ=AXZ, OPEN=OPEN, W=W, D=D, TB=TB, TL=TL), open(f"{OUT}/viewer_laptop/dims.json", "w"))
    print("exported", len(parts), "closed", W, D, round(TB + TL, 1), "TB", TB, "TL", TL, "key", round(KW, 1), "x", round(KD, 1))
