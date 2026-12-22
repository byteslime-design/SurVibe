"""SurVibe 'Clamshell' (laptop-style) CAD. Closed pose: base below, lid on top with the screen facing down.
Units mm. X width (+X right as you face it), Y depth (+Y = back/hinge), Z up."""
import json, os, math
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# ---- Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3, used landscape (from Waveshare's outline drawing)
GW, GD, GT = 114.4, 66.8, 5.0          # glass + LCD (thickness estimated)
AW, AD = 94.40, 56.96                  # lit area
BW, BD, BT = 102.5, 60.0, 1.6          # PCB behind the screen
GAP, CHIPS = 1.5, 3.0                  # LCD->PCB gap, tallest chips (40-pin header snipped short)
# ---- body
W, D = 124.0, 78.0
R_PLAN = 9.0
TB = 12.0                              # base thickness
TL = GT + GAP + BT + CHIPS + 1.4       # lid thickness (12.5)
WALL, TOPW, FLOOR = 1.8, 1.5, 1.2
AXY = D / 2 - 3.4                      # hinge axis (runs along X)
AXZ = TB
CLUTCH_R = 3.3
LID_Y1 = AXY - 3.4                     # lid ends just in front of the hinge barrel
OPEN = -110.0                          # lid opening angle (deg about +X)
# ---- keys (inverted-T + volume pair)
K, P = 14.0, 15.2                      # key size, pitch
CX, CY = 10.0, -24.0                   # centre of the bottom row of the arrow cluster
KEYS = {"Deny": (CX - P, CY, "cross"), "Record": (CX, CY, "mic"), "Approve": (CX + P, CY, "check"),
        "Home": (CX, CY + P, "home"), "Volume down": (-30.0, CY, "minus"), "Volume up": (-30.0, CY + P, "plus")}
SW_H = 4.3
KB_Z0 = FLOOR + 0.2
KB_TOP = KB_Z0 + 1.6
BAT = dict(w=60.0, d=36.0, t=7.0, x=0.0, y=17.0)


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


def bar(x1, y1, x2, y2, w=1.0, h=1.0):
    L = math.hypot(x2 - x1, y2 - y1) + w
    a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return cq.Workplane("XY").center((x1 + x2) / 2, (y1 + y2) / 2).slot2D(L, w, a).extrude(h)


def icon(kind, x, y, z, s=1.0):
    k = s
    if kind == "check": w = bar(-2.6 * k, 0.1 * k, -0.8 * k, -1.8 * k).union(bar(-0.8 * k, -1.8 * k, 2.8 * k, 2.0 * k))
    elif kind == "cross": w = bar(-2.1, -2.1, 2.1, 2.1).union(bar(-2.1, 2.1, 2.1, -2.1))
    elif kind == "home": w = bar(-2.6, 0.2, 0, 2.8).union(bar(0, 2.8, 2.6, 0.2)).union(bar(-2.0, 0.6, -2.0, -2.4)).union(bar(2.0, 0.6, 2.0, -2.4)).union(bar(-2.0, -2.4, 2.0, -2.4))
    elif kind == "mic": w = bar(0, 0.4, 0, 2.6, 2.2).union(bar(-2.2, 0.6, -1.6, -1.2)).union(bar(2.2, 0.6, 1.6, -1.2)).union(bar(-1.6, -1.2, 1.6, -1.2)).union(bar(0, -1.4, 0, -2.8))
    elif kind == "minus": w = bar(-2.4, 0, 2.4, 0)
    else: w = bar(-2.4, 0, 2.4, 0).union(bar(0, -2.4, 0, 2.4))
    return w.translate((x, y, z))


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer, explode=explode, desc=desc, opacity=opacity, metal=metal))


# =============================== BASE ===============================
base = rrect(W, D, TB, R_PLAN).faces("<Z").edges().fillet(3.2).faces(">Z").edges().fillet(1.0)
base = base.cut(rrect(W - 2 * WALL, D - 2 * WALL, TB - TOPW + 0.01, R_PLAN - WALL, 0, 0, -0.01))         # hollow, open at the bottom
base = base.cut(box(W + 2, D, 6.0, 0, AXY - 3.4 + D / 2, TB - 3.6))                                    # hinge recess along the back
base = base.cut(cyl(2 * CLUTCH_R + 0.4, W + 2, -W / 2 - 1, AXY, AXZ, axis="X"))
for nm, (x, y, ic) in KEYS.items():
    base = base.cut(rrect(K + 0.4, K + 0.4, 5, 2.7, x, y, TB - 3))                                       # key openings
base = base.cut(cyl(9.0, 40, -20, -D / 2 - 1.8, TB + 1.6, axis="X"))                                     # thumb scoop to open the lid
for x, y in [(-48, -26), (48, -26), (-48, 26), (48, 26)]:
    base = base.union(cyl(5.0, TB - TOPW - FLOOR - 0.01 - 0.0, x, y, FLOOR).cut(cyl(2.0, 20, x, y, -1)))   # screw posts
add("Base shell", base, "#ecebe7", "base", 0,
    "White sanded SLA resin, MacBook-style: big plan-radius corners, a soft rounded underside and a crisp top edge. "
    "Six key openings, a thumb scoop at the front to lift the lid, and a recess along the back for the hinge.")
bp = rrect(W - 2 * WALL - 0.3, D - 2 * WALL - 0.3, FLOOR, R_PLAN - WALL - 0.15, 0, 0, 0.0)
for x, y in [(-48, -26), (48, -26), (-48, 26), (48, 26)]:
    bp = bp.cut(cyl(2.4, 5, x, y, -1)).cut(cyl(4.2, 0.9, x, y, -0.01))
bp = bp.cut(cq.Workplane("XY").text("Made by Anirudh Suresh", 4.0, 0.3, kind="bold", halign="center", valign="center").translate((0, 8, FLOOR - 0.3)))
add("Base bottom plate", bp, "#e4e3df", "base", -20,
    "Removable bottom (4x M2 screws under the feet). Easter egg: 'Made by Anirudh Suresh' is engraved on its INSIDE, only seen when you open it up.")
feet = None
for x, y in [(-48, -26), (48, -26), (-48, 26), (48, 26)]:
    f = cyl(8.0, 0.8, x, y, -0.8)
    feet = f if feet is None else feet.union(f)
add("Rubber feet (x4)", feet, "#bdbdbb", "base", -20, "Grippy feet so it doesn't slide when you press the keys.")

kb = rrect(76, 34, 1.6, 3.0, -2.0, CY + P / 2 - 2.0, KB_Z0)
add("Key board (your PCB)", kb, "#1f6f43", "keys", 6,
    "Your custom PCB under all six keys: six 6x6 tactile switches, wired up through the hinge to the ESP32-P4 board in the lid.")
sw = None
for nm, (x, y, ic) in KEYS.items():
    s = box(6.0, 6.0, SW_H - 1.0, x, y, KB_TOP).union(cyl(3.5, 1.0, x, y, KB_TOP + SW_H - 1.0))
    sw = s if sw is None else sw.union(s)
add("Tactile switches (x6)", sw, "#2a2c30", "keys", 6, "Omron B3F-1000 6x6 mm switches: short, crisp click.")
DESC = {"Deny": "✗ Deny: tells the agent NO.", "Record": "🎙 Hold to talk: speak to your agent (uses the board's built-in mics).",
        "Approve": "✓ Approve: tells the agent YES.", "Home": "⌂ Home: shows every task/agent that's running.",
        "Volume down": "− Volume down.", "Volume up": "+ Volume up."}
for nm, (x, y, ic) in KEYS.items():
    zc = TB - TOPW - 1.0
    cap = rrect(K, K, TB - 0.2 - zc, 2.5, x, y, zc).faces(">Z").edges().fillet(0.6)
    cap = cap.union(rrect(K + 1.0, K + 1.0, 0.8, 3.0, x, y, zc))
    cap = cap.union(cyl(3.4, zc - (KB_TOP + SW_H) - 0.1, x, y, KB_TOP + SW_H + 0.1))
    cap = cap.cut(icon(ic, x, y, TB - 0.2 - 0.35))
    add(f"{nm} key", cap, "#f5f4f1", "keys", 22, DESC[nm] + " Flush with the deck, so the closed lid never presses it.")

add("Battery 2000 mAh", rrect(BAT["w"], BAT["d"], BAT["t"], 1.5, BAT["x"], BAT["y"], FLOOR), "#8f9399", "base", -10,
    "Adafruit #2011 LiPo (60 x 36 x 7 mm) in the base: it keeps the heavy part low so the open laptop never tips backwards. Two wires go up through the hinge to the board's battery plug.", metal=True)

# =============================== HINGE ===============================
clutch = cyl(2 * CLUTCH_R, W - 2 * 7.0, -W / 2 + 7.0, AXY, AXZ, axis="X").cut(cyl(3.0, W, -W / 2, AXY, AXZ, axis="X"))
add("Hinge barrel (hollow)", clutch, "#dcdbd7", "hinge", 0,
    "MacBook-style full-width hinge barrel with two friction hinges inside its ends (holds any angle). It's hollow: a thin 10-wire ribbon "
    "(6 keys + GND + battery +/−) runs through the middle with a little slack loop, so the screen never needs a cable through the hinge.")
add("Wire ribbon", cyl(2.0, 60, -30, AXY, AXZ, axis="X"), "#c48a2b", "hinge", 0,
    "Flat 10-way ribbon (or 10 thin silicone wires) from the key board + battery in the base to the ESP32-P4 board in the lid.")

# =============================== LID (closed, screen facing down) ===============================
LZ0 = TB
lid_y0, lid_y1 = -D / 2, LID_Y1
LD = lid_y1 - lid_y0
LYC = (lid_y0 + lid_y1) / 2
lid = rrect(W, LD, TL, R_PLAN, 0, LYC, LZ0).faces(">Z").edges().fillet(3.2).faces("<Z").edges().fillet(1.0)
gy = lid_y0 + (D - (D / 2 - LID_Y1)) / 2 - 0.0
gy = LYC
lid = lid.cut(rrect(GW + 0.4, GD + 0.4, GT + GAP + BT + CHIPS + 0.5, 3.2, 0, gy, LZ0 - 0.01))           # pocket for the screen module
lid = lid.cut(cyl(2 * CLUTCH_R + 0.4, W + 2, -W / 2 - 1, AXY, AXZ, axis="X"))
for yy in (gy - 8.6, gy + 8.6):                                                                     # USB-C on the left edge
    lid = lid.cut(cq.Workplane("XY").box(10, 9.6, 3.8).edges("|X").fillet(1.7).translate((-W / 2 + 2, yy, LZ0 + GT + GAP + BT + 1.6)))
lid = lid.cut(cq.Workplane("XY").text("SurVibe", 9, 0.4, kind="bold", halign="center", valign="center").translate((0, LYC, LZ0 + TL - 0.4)))
add("Lid", lid, "#ecebe7", "lid", 40,
    "White resin lid, same MacBook curves as the base. 'SurVibe' engraved on the outside. The screen module drops into the inside face, flush.")
add("4.3in screen (glass + LCD)", rrect(GW, GD, GT, 3.0, 0, gy, LZ0), "#050607", "lid", 40,
    "Waveshare ESP32-P4 4.3\" IPS, 800x480 in landscape, toughened glass, even bezels all round.")
add("Screen (active area)", rrect(AW, AD, 0.03, 0.5, 0, gy, LZ0 + 0.005), "#0d1015", "lid", 40, "Lit area 94.4 x 56.96 mm.")
add("Waveshare ESP32-P4 board", rrect(BW, BD, BT, 1.0, -GW / 2 + 1.2 + BW / 2, gy, LZ0 + GT + GAP), "#1f4f8f", "lid", 40,
    "ESP32-P4 + ESP32-C6 (Wi-Fi 6/BLE 5), dual mics, audio codec, battery charger, power button. 40-pin header snipped short with flush cutters so the lid stays thin.")
add("Board chips", box(BW - 14, BD - 10, CHIPS - 0.2, -GW / 2 + 1.2 + BW / 2 + 2, gy, LZ0 + GT + GAP + BT), "#3a3d42", "lid", 40, "Chips, SD slot and connectors (≤3 mm).")
usb = None
for yy in (gy - 8.6, gy + 8.6):
    u = cq.Workplane("XY").box(7.35, 8.94, 3.2).edges("|X").fillet(1.45).translate((-GW / 2 + 3.2, yy, LZ0 + GT + GAP + BT + 1.6))
    usb = u if usb is None else usb.union(u)
add("USB-C ports (x2)", usb, "#b8bcc2", "lid", 40, "Charge + program (USB-to-UART) and USB OTG, on the left edge of the lid.", metal=True)

LID_LAYER = "lid"


def posed(p, open_):
    if p["layer"] == LID_LAYER and open_:
        return p["shape"].rotate((0, AXY, AXZ), (1, AXY, AXZ), OPEN)
    return p["shape"]


if __name__ == "__main__":
    import shutil
    R = f"{OUT}/laptop_out"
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
        for s in p["shape"].vals():      # viewer gets the CLOSED pose; it animates the lid open itself
            v, t = s.tessellate(0.05, 0.3); off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in v]
            tris += [(a + off, b + off, c + off) for a, b, c in t]
        bb = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"], opacity=p["opacity"], metal=p["metal"],
                        bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax], v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    assy.save(f"{R}/step/SurVibe_Clamshell_open.step")
    cq.exporters.export(cq.Compound.makeCompound(allp), f"{R}/stl/SurVibe_Clamshell_whole_open.stl", tolerance=0.02, angularTolerance=0.15)
    shutil.copy(__file__, f"{R}/step/")
    os.makedirs(f"{OUT}/viewer_laptop", exist_ok=True)
    json.dump(out, open(f"{OUT}/viewer_laptop/parts.json", "w"), separators=(",", ":"))
    json.dump(dict(AXY=AXY, AXZ=AXZ, OPEN=OPEN, W=W, D=D, TB=TB, TL=TL), open(f"{OUT}/viewer_laptop/dims.json", "w"))
    print("exported", len(parts), "closed size", W, D, round(TB + TL, 1))
