"""SurVibe 'Monolith' CAD, rev A. CadQuery.
Units: mm. X = width (+X = right side looking at the screen), Y = height (+Y = top),
Z = thickness (back = 0, screen = +Z).
Run: python3 build_monolith.py -> step/SurVibe_assembly.step, step/parts/*.step, parts.json
"""
import json, os, sys
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/step/parts", exist_ok=True)

# ---------------- main dimensions ----------------
W, H, T = 76.0, 138.0, 13.8
R_PLAN = 10.0
WALL, FRONT_WALL, BACK_T = 2.0, 1.6, 1.6

# display: BuyDisplay ER-TFT043A1-7 + capacitive touch (module outline incl. cover glass)
DISP_W, DISP_H, DISP_T = 67.2, 105.5, 4.65
ACT_W, ACT_H = 53.86, 95.04
OPEN_W, OPEN_H = DISP_W + 0.6, DISP_H + 0.6
OPEN_TOP = H / 2 - 3.5
DISP_Y = OPEN_TOP - OPEN_H / 2
DISP_Z0 = T - DISP_T

# chin / keys
KEY_Y = -55.0
KEY_X = {"Approve": 13.0, "Reject": -13.0}

# main board (in the chin)
PCB_Z0, PCB_T = 5.4, 1.0
PCB_TOP = PCB_Z0 + PCB_T

# battery: Adafruit #2011, 2000 mAh, 60 x 36 x 7
BAT = dict(w=36.0, h=60.0, t=7.0, x=8.0, y=2.0)

# kickstand pocket on the back
POCKET_W, POCKET_H, POCKET_D = 45.0, 71.0, 2.6
POCKET_Y = 4.0
STAND_W, STAND_H, STAND_T = 44.0, 68.0, 2.2
HINGE_D, HINGE_Z = 3.4, 1.8


def rrect(w, l, h, r, x=0, y=0, z=0):
    s = cq.Workplane("XY").rect(w, l).extrude(h)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s.translate((x, y, z))


def box(w, l, h, x, y, z, r=0.0):
    return rrect(w, l, h, r, x, y, z)


def cyl(d, h, x, y, z, axis="Z", sign=1):
    dv = {"Z": (0, 0, sign), "Y": (0, sign, 0), "X": (sign, 0, 0)}[axis]
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*dv)))


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer,
                      explode=explode, desc=desc, opacity=opacity, metal=metal))


POSTS = [(-30.0, -62.0), (30.0, -62.0)]

# ======================= SHELL (front + sides) =======================
shell = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.6).faces("<Z").edges().fillet(1.4)
shell = shell.cut(rrect(W - 2 * WALL, H - 2 * WALL, T - FRONT_WALL, R_PLAN - WALL))           # hollow
shell = shell.cut(rrect(OPEN_W, OPEN_H, 5, 3.0, 0, DISP_Y, T - 3))                          # display window
shell = shell.cut(rrect(OPEN_W + 1.2, OPEN_H + 1.2, 0.6, 3.6, 0, DISP_Y, T - 0.6).edges("<Z").chamfer(0.55))  # soft bevel round the window
for nm, x in KEY_X.items():
    shell = shell.cut(cyl(12.2, 5, x, KEY_Y, T - 3))                                        # key holes
usb_slot = cq.Workplane("XY").box(6, 9.4, 3.6).edges("|X").fillet(1.6).translate((W / 2 - 1, KEY_Y, PCB_TOP + 1.58))
shell = shell.cut(usb_slot)                                                                  # USB-C slot
shell = shell.cut(cyl(1.0, 4, -22, -64, T - 3))                                              # mic hole
for x, y in POSTS:                                                                           # solid posts that hold the board up
    shell = shell.union(cyl(5.0, PCB_Z0 - BACK_T, x, y, BACK_T))
add("Front shell", shell, "#ecebe7", "shell", 0,
    "The main body: front face + all four sides in one piece. White SLA resin (PCBWay UTR-8360), sanded and clear-coated. "
    "Has the display window, two key holes, a USB-C slot on the right side, a tiny mic hole, and two posts that hold the board. No screws: the back cover presses in and is held with hot glue.")

# ======================= DISPLAY =======================
disp = rrect(DISP_W, DISP_H, DISP_T, 2.0, 0, DISP_Y, DISP_Z0)
add("4.3in display + touch", disp, "#050607", "display", 30,
    "BuyDisplay ER-TFT043A1-7: 4.3\" IPS, 800x480, 24-bit RGB, with the capacitive touch panel + cover glass already bonded on. "
    "Outline 67.2 x 105.5 x 4.65 mm. Sits flush in the front window, held from behind by foam tape.")
add("Screen (active area)", rrect(ACT_W, ACT_H, 0.03, 0.5, 0, DISP_Y + 1.5, T + 0.005), "#0d1015", "display", 30,
    "The part of the panel that actually lights up: 53.9 x 95.0 mm.")
fpc = box(24, 6.2, 0.2, 0, DISP_Y - DISP_H / 2 - 2.8, DISP_Z0 - 0.9)
add("Display ribbon (FPC)", fpc, "#c48a2b", "display", 15,
    "40-pin 0.5 mm flex cable from the bottom of the display down into the connector on the main board.")

# ======================= MAIN BOARD =======================
pcb = rrect(W - 2 * WALL - 1.0, 24, PCB_T, R_PLAN - WALL - 0.5, 0, -H / 2 + WALL + 0.5 + 12, PCB_Z0)
add("Main board (PCB)", pcb, "#1f6f43", "board", 0,
    "Your custom 1.0 mm PCB made + assembled by PCBWay. Lives in the 'chin' under the screen. Carries the ESP32-S3, charger, regulator, backlight driver, USB-C, mic and two key switches.")
add("ESP32-S3-WROOM-1 module", box(25.5, 18, 3.1, -14.0, -54.5, PCB_Z0 - 3.1), "#c9ccd1", "board", -6,
    "The brain: WiFi + Bluetooth, 16 MB flash, 8 MB PSRAM. Mounted on the BACK of the board; its antenna end points left, away from the battery.", metal=True)
add("USB-C port", cq.Workplane("XY").box(7.35, 8.94, 3.16).edges("|X").fillet(1.45).translate((W / 2 - 4.1, KEY_Y, PCB_TOP + 1.58)), "#b8bcc2", "board", 0,
    "GCT USB4105 receptacle on the right edge. Charges the battery and flashes firmware.", metal=True)
add("FPC connector", box(26, 4.5, 1.2, 0, -44.0, PCB_TOP), "#2a2c30", "board", 0,
    "Hirose FH12-40S display connector.")
chips = box(3, 3, 1.1, 22, -46, PCB_TOP).union(box(3, 3, 1.1, 27, -46, PCB_TOP)).union(box(2.9, 1.6, 1.1, 22, -63, PCB_TOP))
add("Power chips", chips, "#2a2c30", "board", 0,
    "MCP73831 battery charger, AP2112K 3.3 V regulator and MP3302 backlight booster.")
sw = None
for nm, x in KEY_X.items():
    s = box(3.0, 2.5, 1.6, x, KEY_Y, PCB_TOP)
    sw = s if sw is None else sw.union(s)
add("Key switches (x2)", sw, "#e6e6e6", "board", 0, "Omron B3U-1000P tactile switches, one under each key. Short, crisp click.")
add("Microphone", box(3.5, 2.65, 1.0, -22, -64, PCB_TOP), "#b8bcc2", "board", 0,
    "ICS-43434 digital mic for 'Hold to talk' voice commands. Listens through the tiny hole in the front.", metal=True)

# ======================= KEYS =======================
def bar(x1, y1, x2, y2, w=1.0, h=1.0):
    import math
    L = math.hypot(x2 - x1, y2 - y1) + w
    a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return cq.Workplane("XY").center((x1 + x2) / 2, (y1 + y2) / 2).slot2D(L, w, a).extrude(h)


def icon(kind, x, y, z):
    if kind == "check":
        w = bar(-2.6, 0.1, -0.8, -1.8).union(bar(-0.8, -1.8, 2.8, 2.0))
    else:
        w = bar(-2.1, -2.1, 2.1, 2.1).union(bar(-2.1, 2.1, 2.1, -2.1))
    return w.translate((x, y, z))


for nm, x in KEY_X.items():
    zc = T - 2.8
    cap = cyl(11.6, 2.85, x, KEY_Y, zc).faces(">Z").edges().fillet(0.9)
    cap = cap.union(cyl(14.0, 0.9, x, KEY_Y, zc)).union(cyl(3.0, zc - PCB_TOP - 1.7, x, KEY_Y, PCB_TOP + 1.7))
    cap = cap.cut(icon("check" if nm == "Approve" else "cross", x, KEY_Y, T + 0.05 - 0.35))
    add(f"{nm} key", cap, "#f4f3f0", "keys", 22,
        ("Right key, engraved with a check mark: tells the agent YES. " if nm == "Approve" else "Left key, engraved with an X: tells the agent NO. ") +
        "SLA resin cap with a flange so it can't fall out, and a stem that presses the switch underneath.")

# ======================= BATTERY =======================
add("Battery 2000 mAh", rrect(BAT["w"], BAT["h"], BAT["t"], 1.0, BAT["x"], BAT["y"], BACK_T + 0.1), "#8f9399", "battery", -14,
    "Adafruit #2011 LiPo, 3.7 V 2000 mAh, 60 x 36 x 7 mm. Sits behind the screen.", metal=True)

# ======================= BACK COVER =======================
back = rrect(W - 2 * WALL - 0.3, H - 2 * WALL - 0.3, BACK_T, R_PLAN - WALL - 0.15)
logo = cq.Workplane("XY").text("SurVibe", 8, 0.4, kind="bold", halign="center", valign="center").mirror("YZ").translate((0, 30, -0.01))
back = back.cut(logo)
add("Back cover", back, "#e4e3df", "back", -36,
    "Flat back plate (white SLA resin) with 'SurVibe' engraved. No screws: it presses into the shell and is held with a few dots of hot glue, so you can still pop it open later.")

# ======================= EXPORT =======================
if __name__ == "__main__":
    assy = cq.Assembly(name="SurVibe")
    for p in parts:
        c = p["color"].lstrip("#")
        rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"]).strip("_")
        assy.add(p["shape"], name=safe, color=cq.Color(*rgb, p["opacity"]))
        cq.exporters.export(p["shape"], f"{OUT}/step/parts/{safe}.step")
    assy.save(f"{OUT}/step/SurVibe_Monolith_assembly.step")
    out = []
    for p in parts:
        verts, tris = [], []
        for s in p["shape"].vals():
            v, t = s.tessellate(0.05, 0.3)
            off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in v]
            tris += [(a + off, b + off, c + off) for a, b, c in t]
        bb = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"],
                        opacity=p["opacity"], metal=p["metal"],
                        bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax],
                        v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    json.dump(out, open(f"{OUT}/parts.json", "w"), separators=(",", ":"))
    print("parts:", len(parts))
